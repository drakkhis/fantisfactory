---
name: fantisfactory-asset-pipeline
description: >-
  Comprehensive runbook for creating, aligning, importing, cooking, and deploying
  FantisFactory visual-overhaul models, belts, materials, VFX, and foundation skins
  for Satisfactory 1.2+ (UE 5.6.1-CSS, SML 3.12.1, Blender 5.3.0). Always activate
  alongside blender-model-visual-polish and ue5-material-anti-tiling when building
  any new machine, belt, pole, foundation/wall material, or modifying
  FantisVisualPatcher.
---

# FantisFactory Asset, Material & Visual-Override Runbook

Follow this verified workflow for every Tier 0–9 visual-overhaul target before authoring geometry, shaders, or C++ hooks. Always pair this runbook with **`blender-model-visual-polish`** (geometry hygiene, bevels, `WeightedNormal`, studio QA) and **`ue5-material-anti-tiling`** (macro breakup, DX normals, distance calming), with **this runbook taking strict precedence** on coordinates, sockets, UVs, and ShaderMap invariants.

---

## 1. Pre-Modeling UE5 & Spec Inspection (Mandatory First Step)

Never guess class paths, mesh names, transforms, or sockets. Always inspect both the offline spec dump and live Unreal assets first:

1. Query `docs/vanilla_buildable_specs.json` for `BlueprintClass`, `ConveyorConnections`, `PipeConnections`, `PowerConnections`, `Clearances`, and `extracted_glbs`.
2. Run a headless `UnrealEditor-Cmd` (`-DisablePlugins=LaserPointer`) read-only Python check against `tools/reference/sml/FactoryGame.uproject` to log:
   - **`SubobjectDataSubsystem` SCS parent-component hierarchy:** Record the exact parent component of EVERY `FGColoredInstanceMeshProxy`, `Conveyor*`, `Pipe*`, `Power*`, `BP_ProductionIndicatorInstanced`, and moving/skeletal/VAT mesh component:
     - `Conveyor*`, `Pipe*`, and `BP_ProductionIndicatorInstanced` are typically parented to `RootComponent` (Actor space).
     - **`FGPowerConnectionComponent` (`PowerInput` / `PowerConnection`) is often parented directly to `FGColoredInstanceMeshProxy`** (mesh-local space, meaning its coordinates bypass proxy `RelativeLocation` / `RelativeRotation` completely!).
   - `FGColoredInstanceMeshProxy`: check **`RelativeLocation` and `RelativeRotation`**!
     - Example pitfall: `Build_SmelterMk1_C` rotates its mesh proxy `Yaw = -180 deg` and translates `Y = -30 cm`, whereas `Build_ConstructorMk1_C` and `Build_GeneratorBiomass_Automated_C` have `(0,0,0)` location and `(0,0,0)` rotation.
   - `mInstanceDataCDO->Instances`: check whether the buildable uses `AbstractInstance` lightweight instances (`LW_INSTANCES`), what StaticMeshes & `OverridenMaterials` it sets, and its `RelativeTransform` (hide EVERY vanilla moving sub-mesh, pulley, rotor, piston, or skeletal attachment cleanly).
   - `mDecoratorClass` (`Deco_*`): check for `BPC_PoolableFogPlane_C` (`InputFogPlane`) black conveyor port squares that must be suppressed.
   - `FGVertexAnimatedMeshComponent` (`SM_VAT_*`) / `FGColoredVTXAnimMesh`: inspect `mAnimationStateData` notifies (`FGStaticVFXNotify`, `FGAnimatedVFXNotify`, `FGStaticSFXNotify`), particle properties (`mBurnerParticle`, `mHeatParticle`, `mBigVentSmoke_*`, `mSidePressureSmoke_*`, `mBurnerParticle_*`), AND **`mWireMesh` / `mAnimationAsset` / `bHasWire`** (so dangling vanilla skeletal cable meshes are never spawned!).
   - `FGFactoryLegsComponent` (`FGFactoryLegs_GEN_VARIABLE`): inspect **`mLegSocketNames`** (`foot_01..foot_0N` / `Foot_01..Foot_0N`) and inspect the vanilla `StaticMesh` sockets to confirm their exact `Z = +100 cm` placement & rotations.

---

## 2. Exact Blender → UE5 → Actor Coordinate Math

`tools/blender_ue_toolkit.py` exports FBX with `axis_forward="X"`, `axis_up="Z"`, `global_scale=1.0`, `apply_unit_scale=True`:

- **Blender meters `(bx, by, bz)` → UE Mesh Local cm `(ux, uy, uz)`:**
  - `ux = +100.0 * bx`
  - `uy = -100.0 * by`
  - `uz = +100.0 * bz`
- **Combined Coordinate Rules (`RootComponent` vs `FGColoredInstanceMeshProxy` parent):**
  - If a component (`Input*`, `Output*`, `BP_ProductionIndicatorInstanced`) is parented to **`RootComponent`** (Actor space) and `FGColoredInstanceMeshProxy` has `loc=(0,0,0), rot=(0,0,0)`:
    - `Actor (ax, ay, az) cm = (+100*bx, -100*by, +100*bz)` -> `Blender (bx, by, bz) m = (+ax/100, -ay/100, +az/100)`.
    - Always derive the inverse helper from the proxy's actual `RelativeTransform` when non-identity (like `Build_SmelterMk1_C` where `rot=(0,-180,0), loc=(0,-30,0)` gives `Blender = (-ax/100, (ay+30)/100, az/100)`).
  - If a component (`FGPowerConnectionComponent`) is parented directly to **`FGColoredInstanceMeshProxy`** (mesh-local space):
    - **Ignore the proxy's `RelativeLocation` and `RelativeRotation`** and convert its `RelativeLocation (mx, my, mz)` directly via **`Blender (bx, by, bz) m = (+mx/100, -my/100, +mz/100)`**!
- **Port Hood, Clearance, Glass & Zero-Z-Fighting Standards:**
  - **Conveyor & pipe port hoods and matte-black inset voids:** Conveyor hoods use `1.88 m` clear interior width, sill at `Z = 0.80 m`, iron lintel at `Z = 1.98 m`, and **10–14 cm overlap past the vanilla `Input*`/`Output*` port** so connecting belts seat inside the hood cleanly with zero air gap; always place a recessed matte-black `M_FF_PortVoid` inset plane inside **every** conveyor input and output port hood via `mp.add_port_void_plane(...)` (`0.32–1.15 m` behind the outer mouth, never lit stone/iron/ember backplates) and set `bSuppressDecoratorFogPlanes = true` on vanilla machine overrides. For **every** fluid/steam pipe input/output flange on machines, cisterns, junctions, valves, and pumps, recess a matte-black `M_FF_PortVoid` disc (`~0.10–0.13 m` inside the flange mouth, `2–3 cm` wider than the flange inner bore and `2–3 cm` proud/clear of the copper pipe neck) via `mp.add_pipe_port_void_disc(...)`, and keep every port collar cleanly **proud of plinths, walls, stairs, and handrails (`>= 0.15 m` clear approach corridor, never buried)**. For spline pipes (`SM_FF_CopperPipe_Mk1`), keep strictly **1 material slot** (`MI_FF_CopperPipe_Mk1` for `MF_SplineDeform`) and close all LOD ends with `8 cm` recessed inner bore lips and matte-black end-cap discs mapped to the texture atlas border (`u <= 0.012` / `u >= 0.988`).
  - **Zero coplanar Z-fighting:** Keep furnace grates, ember cores, stone pilaster trim, and overlapping plates strictly offset (`>= 2–6 cm` proud or recessed) from underlying wall faces; never leave coplanar planes (e.g. `4.200 m == 4.200 m`) touching.
  - **Clear static glass & unobstructed lantern chimneys:** Never assign `MI_FF_PneumaticTube_Glass` (`MI_HyperTube_Glass` parent fades opaque blue at distance/LOD) to static machine sight-glasses, siphons, or chimney lanterns; use `M_FF_ClearCisternGlass` with single-walled `mp.bm_open_cylinder(..., recalc_normals=False)` and split any solid chimney pipe cleanly above/below glowing lantern bays.
  - **Power mast:** Place vertical timber/iron post + brass insulator rings + copper core centered at the exact verified `PowerInput`/`PowerConnection` coordinate, grounded cleanly to structural framing via braces/bridges and clearing rotating flywheels/indicator arms.
  - **Production indicator bracket:** Mount a wrought-iron L-bracket to the exact relocated `BP_ProductionIndicatorInstanced` coordinate so the indicator column never floats.
  - **Underground skirt / foundation clearance:** Match vanilla Z bounds (e.g. power poles include an underground plinth down to `Z ~ -0.58 m` so hillside placements don't float).

---

## 2.5 Blender Visual-Polish, Poly-Budget & Texture Hygiene

1. **Shared Geometry Primitives (`tools/models/mesh_primitives.py`):**
   - Route structural meshes through `mp.create_part()` (clean edge bevels, smooth-by-angle + baked `WeightedNormal`), `mp.bm_beam()` (`FF_PRESERVE_UV` axis-aligned UVs preserved in `apply_box_uv`), `mp.add_riveted_iron_strap()`, `mp.add_mullioned_window()`, and `mp.add_gable_roof_details()` rather than raw sharp cubes or unsmoothed cylinders.
   - Use `bevel_segments=1` (or `bevel_width=0.0` on tiny rivets/rungs) on high-count decorative trim so silhouettes stay crisp within real-time LOD0 budgets (with UE5 auto-LODs): **`<= 50k` tris** (High-Poly Hero Tier: hero vehicles, Keep/Spire landmarks, and intricate Direct3D-V3 hero sculpts), **`<= 25k` tris** (intricate hero machines), **`<= 12k` tris** (standard procedural machines/chests/towers), **`<= 5k` tris** (spammable logistics/poles/equipment).
   - Keep studio lights, camera rigs, and `LightPath` backdrop setups strictly outside `Export_Model` (inside `Studio_Icon_Rig` / non-exported collections).
2. **DirectX Normal Map Orientation (`NormalDX`):**
   - UE5 uses DirectX normals (`+Y` = `Green` down / embossed). Whenever rotating a procedural plank/belt normal patch **90° CCW** (`np.rot90(..., k=1)`), always transform `(nx', ny') = (ny, 1.0 - nx)` in `[0, 1]` float space (verify visually with oblique highlights).
   - Keep custom roller belts seamless across `dV = 0.25` (512px) with `U=0.500` seam integrity and `Alpha = 255`.

---

## 3. Conveyor Belts, Splines & Materials (Zero Crash Rules)

1. **NEVER duplicate `/Game/FactoryGame/MasterMaterials/MM_ConveyorBelt` into a custom `BLEND_Masked` master material.**
   - *Why:* With `r.Shaders.RemoveUnusedInterpolators=1`, UE 5.6 `RemoveUnusedInputs` strips `FDepthOnlyPS` down to `[SV_Position, COLOR1, TEXCOORD0, SV_IsFrontFace]` while `RemoveUnusedOutputs` preserves 9 VS outputs on `TDepthOnlyVS` due to `MF_SplineDeform`'s custom HLSL. This causes a fatal D3D12 PSO mismatch (`error 80070057`, `PipelineStateCache.cpp:533`).
2. **Always inherit from vanilla `/Game/FactoryGame/Buildable/Factory/ConveyorBeltMk1/Material/MI_ConveyorBelt_Mk1_01`** (or the tier's vanilla `MI_ConveyorBelt_Mk*_01`).
   - Keep **only** the proven shared opaque 3-texture PBR `UMaterial`s, `M_FF_EmberGlow`, and the 3 shared translucent fluid/glass materials (`M_FF_ClearCisternGlass`, `M_FF_CisternLiquid`, `M_FF_CisternGas` — all `RM_NONE` + `TLM_VOLUMETRIC_DIRECTIONAL` / `TLM_VOLUMETRIC_NON_DIRECTIONAL`, strictly never `TLM_SURFACE`, which breaks DX11 `PCD3D_SM5` cross-compilation on Linux) in `FantisFactory/Content/Materials/` (**5 `ShaderMapHash`es total** across all 4 Windows formats).
3. **Prevent FICSIT Orange Paint Tinting on Custom Belt Textures:**
   - Set **BaseColor Alpha = `255`** everywhere (`Alpha=255` masks out paint tint in `MM_ConveyorBelt`).
   - Ensure `compression_no_alpha = False` and `srgb = True` on the BaseColor texture (`ue_import_pipeline.py` enforces this for `kind="srgb"`).
4. **Belt UV Atlas & 3D Open-Air Gaps:**
   - **Left half (`U in [0.0, 0.5)`):** Stationary side rails (`U in [0.03, 0.34]`) and stationary iron hardware/axles (`U in [0.39, 0.485]`). Never let any UV cross `U = 0.500`.
   - **Right half (`U in (0.5, 1.0]`):** Scrolling elements (`dV_blender / dX < 0` on top surface, matching `MM_ConveyorBelt`).
   - For slatted / roller belts with see-through gaps, use **real 3D smooth-shaded circular rollers + stationary iron axles** over low cross-beams instead of alpha cutouts. Lock periodic drum tiles (`512 px` / `dV = 0.25`) cleanly.
5. **Poles & HISM:**
   - Conveyor poles use `AFGBuildablePole::mPoleVariations[0..3].StaticMesh` + `AbstractInstance` replacement.

---

## 4. Machine VFX, Sockets & Decorator Fog Planes

1. **Remove floating black port squares (`BPC_PoolableFogPlane_C`):**
   - Set `bSuppressDecoratorFogPlanes = true` in `FFantisVisualOverride`. `FFantisVisualPatcher::PatchDecoratorFogPlanes` strips `BPC_PoolableFogPlane_C` / `*FogPlane*` SCS nodes on `mDecoratorClass` and clears `SparseData->mFogPlaneLocations` / `FogPlaneMesh`.
2. **Swap `SM_VAT_*` without triggering `"Missing mesh"` log spam:**
   - Export a tiny `2 cm` stone/iron cube buried inside solid machine geometry (`SM_FF_StoneBloomery_VfxSockets` or machine-specific proxy) as `HiddenVfxProxyMeshPath`, instead of setting `StaticMesh = nullptr`.
3. **Custom VFX/SFX & Mandatory Factory Leg Sockets (`SOCKET_*`):**
   - `UStaticMeshSocket::SocketName` is read-only in UE Python! Always create Blender Empty nodes named `SOCKET_<ExactSocketName>` inside `Export_Model` (UE Interchange converts them into `UStaticMeshSocket`s), then snap `relative_location`, `relative_rotation` (`unreal.Rotator(pitch=..., yaw=..., roll=...)` — NEVER positional args, which are `(roll, pitch, yaw)` in UE5 Python!), and **always reset `relative_scale = (1.0, 1.0, 1.0)`** via `mesh.find_socket()` / `mesh.get_sockets_by_tag("")` in `tools/ue_import_pipeline.py`. Blender's FBX exporter (`apply_unit_scale=True`) exports `SOCKET_*` Empties with `scale = 100.0`, which otherwise causes `SpawnSystemAttached` (`KeepRelativeOffset`) to scale Niagara/Cascade emitters by `100x`!
   - **Factory Leg Sockets (`foot_01..foot_0N`):** Every machine whose Blueprint has `UFGFactoryLegsComponent` MUST export `SOCKET_foot_01..foot_0N` matching `mLegSocketNames` (typically at `Z = +100 cm` directly beneath corner plinths) on its primary replacement `StaticMesh`. Missing `foot_*` sockets cause `HasValidLegs()` / hologram floor checks to reject flat ground with `"Ground too uneven to build"`.
4. **Chimney Smoke, Crown-Only Vent Sockets, VAT Wire/Cable Suppression & Non-Chimney Machines:**
   - When relocating smoke (Stone Bloomery, Distillation Alembic): set `bRelocateChimneyVfx = true`, pass `ChimneyVfxVatLocalLocation` and `ChimneyVfxActorLocation`, populate `SuppressVfxPropertyNames`, update `UFGStaticVFXNotify::LocalTransform` in `mAnimationStateData`, and disable `UFGAnimatedVFXNotify`.
   - **Relocate ALL secondary vent sockets (`BigVent_*`, `SideVent_L/R_*`, `BurnerVent_*`) directly onto your fantasy chimney crowns** so stray smoke can physically never spawn in the middle of retorts/hulls even if a Blueprint event or timer reactivates an emitter.
   - `FantisVisualPatcher` hooks all 4 factory effect lifecycle transitions (`TryStartProductionLoopEffects`, `TryStartIdlingLoopEffects`, `TryStopProductionLoopEffects`, and `GainedSignificance_Implementation`) alongside `OnBuildableBeginPlay` so both idling and save-loaded/streamed machines suppress stray emitters identically to active ones.
   - When disabling misplaced vanilla VAT welding sparks/steam (e.g. Timber Sawmill): set `bDisableVatVfx = true` so `UFGStaticVFXNotify` and `UFGAnimatedVFXNotify` are disabled while SFX notifies remain intact.
   - **VAT Wire/Cable Suppression:** Hidden `UFGVertexAnimatedMeshComponent` / `UFGColoredVTXAnimMesh` components (e.g. `AnimatedMesh` on `Build_ConstructorMk1_C`) can carry `mWireMesh` / `mAnimationAsset` / `bHasWire` / `bNeedsSimulationForWires` and spawn animated `USkeletalMeshComponent` cables (`SetupWireMesh()` / `mSpawnedWireMeshComponent`) hanging in mid-air even after swapping their `StaticMesh`. Always clear those properties on templates and sweep attached/wire `USkeletalMeshComponent`s in `FFantisVisualPatcher`.

---

## 4.5 Native C++ Buildables & SML Hooking Rules

1. **Virtual `UObject` Hooks:** Always use `SUBSCRIBE_UOBJECT_METHOD_AFTER` / `UNSUBSCRIBE_UOBJECT_METHOD` (never `SUBSCRIBE_METHOD_AFTER`) for virtual `UObject` methods such as `AFGBuildGun::Equip` or `BeginPlay`.
2. **Native C++ Buildable Subobjects:** Pure native C++ buildables (e.g., `AFFBuildableWindmill`) do not inherit post-construction CDO subobject edits onto spawned instances. Keep non-moving `UStaticMeshComponent`s and attached `UFGFactoryLegsComponent` at `EComponentMobility::Stationary`, bind cached meshes in `PostInitProperties()`, `OnConstruction()`, and *before* `Super::BeginPlay()`, and keep `ConfigureCDOVisuals()` populating the CDO for holograms.
3. **3-Column Look-At Prompt Formatting:** Format `GetLookAtDecription` as a single line (`Press [%s] to ...`) so Satisfactory's 3-column `[Key]` HorizontalBox prompt aligns cleanly without wrapping `Press` below the key badge.
4. **CL-520140 & `msvc-wine` Alignment:** Target `UE 5.6.1-css-87` + `SML 3.12.1` (`CL-520140`) and keep `WINE_MSVC_SHORT_PREFIX` (`s:`) enabled for `cl.exe`, `link.exe`, and `lib.exe` in `wine-msvc.sh` so `#pragma once` never collides across `s:\` and `z:\`.

---

## 5. Foundations, Materials & Anti-Tiling (Shipping-Safe Swaps)

1. **Shared World-Space Anti-Tiling Graph (5-`ShaderMapHash` Invariant):**
   - Define custom opaque PBR materials under `"materials"` in `assets/packs/manifests/ue_import_manifest.json` using 2048×2048 seamless `BaseColor`, `NormalDX`, and `ORM` (`R=AO, G=Roughness, B=Metallic`) textures plus per-material `anti_tiling` scalars and shared `T_FF_MacroVariation_Linear`.
   - `tools/ue_import_pipeline.py` builds the identical 5-sampler world-space anti-tiling graph (`SSM_WRAP_WORLD_GROUP_SETTINGS`, dual-scale macro variation, roughness `Clamp`, `PixelDepth` distant roughness & normal calming; UE 5.6 shortened pin names `"UVs"`, `""`, `"Min"`, `"Max"`) on every opaque PBR material so **all opaque PBR materials share 1 single `ShaderMapHash`**, alongside `M_FF_EmberGlow` and the 3 shared translucent fluid/glass shaders (`M_FF_ClearCisternGlass`, `M_FF_CisternLiquid`, `M_FF_CisternGas`, all `RM_NONE` + `TLM_VOLUMETRIC_*`) = **strictly 5 `ShaderMapHash`es total** across all platforms.
   - **Save-load-safe fluid indicators (`AFGBuildablePipeReservoir` / `AFGBuildablePipelineFlowIndicator`):** Never call `Reservoir->GetFluidDescriptor()` during `Super::BeginPlay()` before `mPipeConnections` is initialized (`mPipeConnections[0]` out-of-bounds crash on save load). Defer initial fluid visual synchronization to `TickFluidVisuals` via `bNeedsInitialSync`, guard with `HasActorBegunPlay()`, and read through `FFantisVisualPatcher::ReadReservoirIndicatorData(...)` verifying `mPipeConnections.Num() > 0 && IsValid(mPipeConnections[0])`.
2. **NEVER call `UStaticMesh::SetMaterial()` at runtime!**
   - `UStaticMesh::SetMaterial()` is `#if WITH_EDITOR`-only and fails Shipping cross-compilation.
   - Instead, guard under `#if !UE_SERVER`, keep the material and each `UStaticMesh` alive via `FFantisFactoryModule::KeepAssetAlive(...)`, and assign:
     - `Mesh->GetStaticMaterials()[SlotIdx].MaterialInterface = CustomMat;`
     - AND update `Entry.OverridenMaterials` on `UAbstractInstanceDataObject` (`mInstanceDataCDO->Instances`) for the target `Build_Foundation_*`, `Build_Ramp_*`, and `Build_QuarterPipe*` CDOs.
   - Also override `mSmallIcon` and `mPersistentBigIcon` on `MaterialDesc_Foundation_Default_C` and `Desc_Foundation_*` / `Desc_Ramp_*`.

---

## 6. Post-Tier Generation Hardening, Verification & Deployment Checklist

Always execute in this exact order after generating any new tier or revising assets:

1. **Texture, AAA Model & Icon Parity Generation:**
   - `.venv/bin/python tools/models/<texture_script>.py` (if applicable)
   - `/usr/bin/blender --background --python-exit-code 1 --python tools/models/<model_script>.py`
   - Run icon parity check: `.venv/bin/python tools/normalize_icons.py --audit` (if any new square icons fall outside `0.89–0.95` fill or clip an edge, run `/usr/bin/blender --background --python-exit-code 1 --python tools/normalize_icons.py -- --batch-blender --normalize-remaining --audit`).
   - **Visually inspect regenerated `512px` icons, `/tmp/qa_icons_grid.png`, and 3-angle `QA_*.png` strips (`Hero / Rear / Close-Up` on `#2B2E34`) via `read_file`** (confirm poly budgets, SCS parent-space power/port/indicator alignment, unburied pipe/belt ports, zero Z-fighting proud trim, clear `M_FF_ClearCisternGlass`, unobstructed lantern bays, and crown-only vent sockets) before UE import.
2. **Manifest & UE5 Import (4-Plugin Split):**
   - Route Static/Skeletal Meshes & Materials to `/FantisFactory/...`, Icons/Slides/UI Theme to `/FantisFactoryIcons/...`, Audio to `/FantisFactoryMedia/...`, and Fauna to `/FantisFactoryFauna/...`.
   - `.venv/bin/python tools/ue_import_pipeline.py --validate-only`
   - `source tools/env.sh && FANTIS_UE_MANIFEST=<manifest> "${UE_EDITOR_CMD}" "${UPROJECT}" -DisablePlugins=LaserPointer -unattended -nop4 -nosplash -NullRHI -run=pythonscript -script="${REPO_ROOT}/tools/ue_import_pipeline.py" -- --manifest <manifest>`
   - Confirm `Content/` across all 4 plugins (`FantisFactory`, `FantisFactoryMedia`, `FantisFactoryIcons`, `FantisFactoryFauna`) remains strictly pure (`.uasset`/`.umap` only!).
3. **C++ Build, Tests & Release Package:**
   - `./tools/run_tests.sh` (pure C++20 progression/audio/UI/icon tests + Python compile + `--validate-only` + `normalize_icons.py --audit --no-qa`)
   - `./tools/build_editor.sh` (verify Linux Editor C++ compile = 0 errors/warnings)
   - `./tools/package_asset_packs.sh [--media|--icons|--fauna|--all]` whenever assets in `FantisFactoryMedia`, `FantisFactoryIcons`, or `FantisFactoryFauna` changed (verifies 0 shaders in companion packs)
   - `./tools/package_release.sh` (Shipping Win64 + Win64Server + LinuxServer)
   - Audit all 4 `FantisFactory/Saved/Cooked/Windows/FactoryGame/Mods/FantisFactory/Content/ShaderAssetInfo-FantisFactory-*.assetinfo.json` (`PCD3D_SM5`, `PCD3D_SM6`, `SF_VULKAN_SM5`, `SF_VULKAN_SM6`) by counting unique `ShaderMapHash` values -> confirm **strictly 5 `ShaderMapHash`es** per format, `0` shader compile errors, and zero custom belt/masked shaders.
4. **Local Playtest Deploy & Env Sanity Check:**
   - `./tools/deploy_local.sh` (deploys `FantisFactory`, `FantisFactoryMedia`, `FantisFactoryIcons`, `FantisFactoryFauna`, and `HudItemTooltips` to BOTH SatisSwap `/home/drakkhis/.local/share/SatisSwap/profiles/FanyisFactory Testing/` AND `Game/FactoryGame/Mods/`, plus syncs all 4 `LinuxServer` packs to the remote dedicated server)
   - `./tools/check_env.sh` (`ALL CHECKS PASSED.`)
5. **Git & GitHub Push Policy (Skip Git LFS for Now):**
   - Do **not** run `git lfs push`, `git lfs pull`, or `git lfs fetch` against `origin` (`drakkhis/fantisfactory`) — GitHub LFS uploads are intentionally skipped for now.
   - When explicitly asked to push commits or tags to GitHub, always run **`GIT_LFS_SKIP_PUSH=1 git push ...`** (or **`git push --no-verify ...`**) so only code, scripts, manifests, docs, and LFS pointer stubs are pushed while keeping `.gitattributes` and local `.git/lfs/objects/` intact on disk.
   - Ship compiled `.smod` packs and lightweight `*Server.zip` archives via **GitHub Releases** (`gh release create`/`upload`), not Git LFS.
