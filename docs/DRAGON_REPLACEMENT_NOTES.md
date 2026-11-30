# Dragon Replacement: Vanilla Manta Findings (Phase 1)

Source: extracted from the game paks with `tools/extract_vanilla_models.sh --dump-assets Wildlife/Manta --out build/manta`.
This is a new read-only mode added to `FantisExtractor` that dumps every export of matching packages as JSON.

## Assets (`/Game/FactoryGame/Character/Creature/Wildlife/Manta/`)
| Asset | Notes |
|---|---|
| `BP_Manta` | Actor, SCS root `DefaultSceneRoot` → `RootComponent` → `Manta_01` skeletal mesh. `mSecondsPerLoop = 30.0`, `RemoteRole = ROLE_None` (**client-local, not replicated**). Interaction/use functions exist, but it is ambient. |
| `Mesh/Manta_01` | SkeletalMesh. Bounds BoxExtent about **X 1200, Y 2218, Z 782 cm** (~44 m wingspan, ~24 m long). Origin (-320, 0, -154). Physics asset: `Manta_01_PhysicsAsset`. |
| `Mesh/Manta_01_Skeleton` | Bones: `root > pelvis > spine_01 > spine_02 > neck > head`; `tentacle_*`; `wing_r_01..07+` / `wing_l_*` off `spine_02`. |
| `BP_MantaAnim` | AnimBP: `AnimGraph` only, one state machine with a `RandomPlayer` over `Animation/Flying_01..03` (8.3 s each). No event-graph logic. |
| `Material/MI_Manta_01`, `MI_MantaCards_01` | Instances of `/Game/FactoryGame/MasterMaterials/MM_Creature` (+ TX_Manta* textures). |

## Baby mantas
They are **not** a separate actor. `BP_Manta` has **8 `StaticMeshComponent`s** (`StaticMesh`, `StaticMesh1..7`):
- Mesh: `/Game/FactoryGame/Character/Creature/Wildlife/Bird/BirdRed/Mesh/VAT/BirdFlying`. This is a **vertex-animation-texture bird mesh**, reused here as the "baby" flyers.
- Attached to bones `spine_01` (`StaticMesh`, `2`, `3`) and `spine_02` (`1`, `4`–`7`).
- Spread around the manta with fixed relative locations (about ±1000–2400 cm) and rotations (Pitch -90, Yaw 0/180, Roll about -105/+85).

## Movement
Flight is not inside `BP_Manta` (no timeline or spline nodes). `mSecondsPerLoop = 30` is read by the **level/placement side** (the actor is probably placed or moved by a world-level system). The motion driver still has to be traced (see below).

## Consequences for the dragon swap
1. Swap **`Manta_01` SkeletalMeshComponent's mesh and AnimClass**. The reference mod does the same via `SetSkeletalMeshAsset`. The AnimBP must be replaced too, because `BP_MantaAnim` is bound to `Manta_01_Skeleton`. Our dragon needs its own skeleton and a looping fly/glide `AnimSequence` (or a one-state AnimBP).
2. Baby flyers are static VAT meshes, so the **hatchlings can be rigid or VAT meshes**. Easiest: replace the 8 `BirdFlying` static meshes with a small rigid hatchling (wings posed mid-flap), or add a VAT bake later. Loose per-component attach offsets already provide the formation.
3. **Scale:** the manta is ~44 m across. A dragon at that size would be enormous. Choose a scale (probably 0.3–0.5×) and tune the hatchling offsets.
4. `RemoteRole = ROLE_None`: the swap is purely client-side, so the mod needs no server component (`RequiredOnRemote=false`) and should skip dedicated servers.
5. The adult and its 8 babies are already placed correctly by vanilla. No spawn or path logic is needed.

## Still to trace
- [ ] Which system moves `BP_Manta` (search the ubergraph and `mSecondsPerLoop` consumers, such as a level BP or a sky manager).
- [ ] Number of mantas in the world, and whether `BP_Manta` is spawned (needs a BeginPlay hook) or placed in a streamed sublevel (swap after streaming).
- [ ] Whether `MM_Creature` is compatible with our material rules (the 2-ShaderMap rule can't use it for new materials: the dragon should use the shared opaque PBR material).

---

# Phase 2: Unity asset evaluation

Tools added: `tools/unity_unpack.py` (list/extract a `.unitypackage` to its real folder layout), `tools/inspect_fbx.py` (tris, bones, dims, actions via `blender -b`), `tools/render_clay.py` (workbench preview).
Extracted to `build/unity_dragons/` (git-ignored). Reports and previews: `build/unity_dragons/reports/`.
All three packs are **Malbers Animations / InfinityPBR** products. The license has not been checked (see the open items).

| Candidate | Variant | Tris | Bones | Size | Animation | Verdict |
|---|---|---|---|---|---|---|
| **Unka the Dragon** | Poly Art | **10.7k** | 103 | 11 m wingspan, 7.6 m long | `Unka Fly InPlace.FBX` (1493 frames), `Fly Root` | **Adult pick.** In budget (<= 12k), proper wings, has a flight loop. |
| Unka | Realistic (`Unka.FBX`) | 30.9k (+29 shape keys) | 104 | same | same | Needs decimation to <= 12k. Best textures: albedo, normal, roughness, metallic, emissive in red/green/brown/black. |
| **Little Tiger Dragon** | PolyArt | **1.6k** | 43 | 1.36 m long | `TD_Air In Place.FBX` (750 frames, shared 43-bone skeleton) | **Hatchling pick.** Far under the 5k budget. Wings are small and folded in bind pose, so a flying pose is needed. |
| Little Tiger | Realistic | 12.4k | 43 | same | same | Too heavy for 8 small flyers (96k total). |
| InfinityPBR Dragons v40 | `Dragon_Master05_NoRider` | n/a | n/a | n/a | n/a | **Blender FBX import fails** (`KeyError: DragonRoot`, broken skin hierarchy). Needs another importer (Assimp or FBX2glTF) if wanted. Textures not extracted yet. |

Visual check: [Unka PolyArt](../build/unity_dragons/reports/unka_polyart.png) is a clean, believable dragon (T-pose, wings spread). [Tiger PolyArt](../build/unity_dragons/reports/tiger_polyart.png) is a faceted, stylised baby with small wings; the stylisation is a mismatch with Unka's smooth Poly Art shading, so the hatchlings should probably use a **matching finish** (smooth the shading with WeightedNormal).

## Recommendation
- **Adult:** Unka Poly Art (10.7k tris), with its Fly InPlace loop. Use the Realistic textures only if we decimate the Realistic mesh (a later optional upgrade).
- **Hatchlings:** Little Tiger PolyArt (1.6k tris) x8.
- **Skeletal vs rigid hatchlings:** the 8 vanilla babies are static meshes, so the simplest first slice is **rigid hatchling meshes posed mid-glide** (wings extended through bone posing in Blender), then upgrade to skeletal with `TD_Air In Place` later.
- **Textures:** reuse the shared PBR material, so bake Unka's albedo/ORM into the existing shared opaque PBR setup (no new master material). Emissive eyes can use `M_FF_EmberGlow`.

## Open items
- [ ] **License:** confirm that the Malbers/InfinityPBR EULA allows use in a distributed game mod (raw model redistribution is typically not allowed, and a cooked, non-extractable mod asset may still be a grey area).
- [ ] Trace what drives the Manta's 30 s loop (Phase 1 leftover).
- [ ] Choose colour (Unka has red, green, brown, black, blue, pink, yellow variants).

---

# Phase 2b: Purchased packs (Magic Pig Games / Infinity PBR)

Downloaded by the user via the Unity Editor to `~/.local/share/unity3d/Asset Store-5.x/Magic Pig Games Infinity PBR/3D ModelsCharactersCreatures/`:
- `Dragons 2 - Fantasy RPG.unitypackage` (1.2 GB)
- `Dragons - Fantasy RPG - Customizable Dragon Pack.unitypackage` (0.9 GB)

These are genuine store downloads (the earlier `unityassetcollection.com` re-uploads are **not** used for publishing). Extracted models and textures: `build/unity_dragons/dragons2/`, `dragons1/`. No license file is in the packages.

| Asset | Tris | Bones | Size | Notes |
|---|---|---|---|---|
| Dragons 2 `YoungDragon.FBX` | 91k (7 meshes: Body 33k, HeadA 23k, Fins 8.6k, Spikes 9k, Carapace 6k, TailA 7k, TailB 4k) | 80 | 6.3 m x 5.2 m | One 4165-frame stacked take. Colour sets: **Black**, Blue, Green, Red, White (PBR AlbedoTransparency, and so on). Alternate heads A/B/C in `_v2` (113k). |
| Dragons 1 `Dragon_Master05_NoRider.FBX` | n/a | n/a | n/a | Still fails Blender import (`KeyError: DragonRoot`). |

- Blender can't read the in-between blendshapes in these FBX files, so `tools/inspect_fbx.py` and `tools/render_clay.py` now skip blendshapes on import (not needed for flight).
- To reach the 12k-tri budget the Young Dragon needs about 8x decimation, with texture bake and retopology of the head. Unka Poly Art (10.7k) needs none.

---

# Phase 2c: HEROIC FANTASY CREATURES FULL PACK VOL 1 (ProtoFactor)

Package: `~/.local/share/unity3d/Asset Store-5.x/PROTOFACTOR INC/3D ModelsCharactersCreatures/HEROIC FANTASY CREATURES FULL PACK VOL 1.unitypackage` (3 GB, genuine store download, no license file inside). Extracted (Mountain Dragon + Wyvern only) to `build/unity_dragons/hfc1/`.

| Asset | Tris | Bones | Size | Textures | Animations |
|---|---|---|---|---|---|
| **Mountain Dragon** `SK_MountainDragon` | **20.5k** | 94 | 18.9 m wingspan | **1 material, 4096² BaseColor / Normal / Occlusion / MetallicSmoothness / Emissive** | `Glide` (61 f), `FlyNormal` (24 f), `FlyStationary`, plus many more in the pack |
| Wyvern `SK_Wyvern` | 21.4k | 74 | 13.5 m | 1 material, PBR set | `Fly` (30 f), `FlyStationary` |

- Both import in Blender with a pose that already has the wings spread (clean previews: `reports/mountain_dragon.png`, `reports/wyvern.png`).
- Mountain Dragon is by far the best fit: single material and a dedicated Glide loop. It needs about 1.7x decimation to reach 12k, which is easy at this triangle count.
- The importer scripts also needed a second workaround: Blender raised `KeyError` for skinned meshes (`armature_setup`). It is fixed in `tools/inspect_fbx.py` and `tools/render_clay.py`, and **this also made the Infinity PBR `Dragon_Master05` import work** (89.6k tris).

---

# Phase 3: Blender prep (Mountain Dragon, black) - DONE

Run: `.venv/bin/python tools/models/dragon_textures.py` then `blender -b --python-exit-code 1 --python tools/models/dragon_mesh.py` (from `build/unity_dragons/out/`). Everything lands in `build/unity_dragons/out/` (git-ignored: licensed source).

| Output | Result |
|---|---|
| `SK_FF_Dragon.fbx` | **12,000 tris** (from 20,460), 94 bones, single UV set, `A_FF_Dragon_Glide` action (61 frames, loopable glide) |
| `SM_FF_DragonHatchling.fbx` | **3,000 tris**, static, baked mid-glide pose (frame 30). Scale (about 0.25-0.35x) is applied in UE. |
| `T_FF_Dragon_BaseColor.png` | 2048 sRGB, black/charcoal recolour (bone-pale horns, teeth and claws kept) |
| `T_FF_Dragon_NormalDX.png` | 2048, green flipped (Unity OpenGL to UE DirectX) |
| `T_FF_Dragon_ORM.png` | 2048, R=AO, G=roughness (clamped 0.16-0.92), B=metallic |
| `T_FF_Dragon_Emissive.png` | 1024 (mouth-fire glow) |
| `QA_*.png`, `reports/QA_contact.png` | Hero / Rear / Close-Up on `#2B2E34` for the adult and hatchling, all inspected |

Poly budget: adult 12k (`<= 12k` machines/large), hatchling 3k (`<= 5k`).

## Flags for Phase 4 (UE import)
1. **Facing:** the nose points Blender -Y. Verify in the UE editor and set a yaw offset on import or on the component (Manta faces its own forward axis).
2. **Material, a real conflict with the 2-ShaderMap rule:** the shared opaque PBR graph is *world-space* anti-tiling. A UV-mapped skinned creature can't use it. Plan: a MaterialInstance of **vanilla `/Game/FactoryGame/MasterMaterials/MM_Creature`** (as `MI_Manta_01` does: params `TX_BaseColour`, `TX_Normal`, `TX_AOMasks`, `TX_Relf`). It adds no ShaderMap of our own, but we need to learn the channel layout of `TX_AOMasks` and `TX_Relf` and repack to match (inspect the MM_Creature graph first). If that fails, the fallback is a third ShaderMap, which needs your sign-off.
3. `tools/ue_import_pipeline.py` only imports static meshes (`import_as_skeletal=False`). It needs a skeletal branch (skeleton, anim sequence, and a tiny one-state AnimBP or `PlayAnimation` looping).
4. The 8 baby slots are `StaticMeshComponent`s on `spine_01/02`. They should be re-pointed to `SM_FF_DragonHatchling` and rescaled, with offsets re-tuned for the dragon's scale.

---

# Phase 4: Unreal import + runtime swap - DONE (not yet playtested)

**Import** (`FANTIS_UE_MANIFEST=assets/packs/manifests/ue_import_manifest_dragon.json`, see `tools/ue_import_pipeline.py`, new `skeletal_meshes` section and `skip_full_save` flag so other mod assets aren't re-saved):
- `/FantisFactory/Creatures/Dragon/`: `SK_FF_Dragon` (+ `_Skeleton`, `_PhysicsAsset`, anim `SK_FF_Dragon_Anim`), `SM_FF_DragonHatchling` (auto LODs 3000/1500/750/374 tris), `MI_FF_BlackDragon` + 4 textures. All `.uasset` (Content stays pure).
- `MI_FF_BlackDragon` is an instance of vanilla `MM_Creature` (same params as `MI_Manta_01`), so **no new mod ShaderMapHash**. Textures use the vanilla layout seen in `TX_MantaMain_*`: AOMasks R=AO; Refl R=Metallic, G=Roughness, B=EmissiveMask (the layout is inferred, **verify in game**).
- Skeleton: 95 bones, bone names have spaces replaced (`MountainDragon_-Spine`, `-Spine1`, `-Head`...).

**Runtime** (`FFantisVisualPatcher.cpp`, `ApplyMantaDragonOverride()`, called from `ApplyAllVisualOverrides()` so it runs at game-instance/world-module init, before levels spawn mantas; Shipping-only, client-only):
- Patches `BP_Manta_C` SCS templates (same pattern as `PatchBlueprintHierarchy`, with cooked-instancing caches invalidated):
  - `Manta_01` skeletal template: dragon mesh, no AnimClass, single-node looping `SK_FF_Dragon_Anim`, yaw -90 (mesh nose is +Y), scale 1.6.
  - 8 baby static templates: `SM_FF_DragonHatchling` at scale about 0.2x, reattached to the component origin (the Manta bones `spine_01/02` don't exist on the dragon), in a loose V-formation behind the adult.
- Assets kept alive with `KeepAssetAlive`. Linux editor build: **0 errors, 0 warnings**. `./tools/run_tests.sh`: pass.

## To verify in game (needs `package_release.sh` then `deploy_local.sh`)
- Facing, scale (adult 1.6x), and hatchling formation: constants at the top of `ApplyMantaDragonOverride()` in `FantisVisualPatcher.cpp`.
- MM_Creature channel mapping: Refl G as roughness, B as emissive mask, and whether `MM_Creature` shows the dragon darker or shinier than expected.
- Whether placed `BP_Manta` instances pick up the template change (fallback: a BeginPlay hook).
- Hatchlings are static (frozen mid-glide). A subtle bob or flap tick could come later.
- **Licensing:** packaging will bundle `Content/Creatures/` (derived from third-party assets). Local playtest only. Add a `package_release.sh` guard or exclude the folder before any public release.
