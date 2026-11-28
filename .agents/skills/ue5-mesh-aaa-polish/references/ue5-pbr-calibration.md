# UE5 PBR Calibration & 2-ShaderMap Rules (FantisFactory)

## 1. Unreal Engine 5 vs. glTF / Second Life Texture Rules
| Property | Second Life / glTF 2.0 | Unreal Engine 5 (`FantisFactory`) |
| :--- | :--- | :--- |
| **Normal Map Y Axis** | OpenGL (`+Y` Green Up) | **DirectX (`-Y` Green Down, `TC_Normalmap`)** |
| **ORM Channel Order** | Linear `R=AO, G=Roughness, B=Metallic` | Linear `R=AO, G=Roughness, B=Metallic` (`TC_Masks`) |
| **BaseColor** | sRGB (stripped of gloss alpha) | sRGB (`TC_Default`) |
| **Target Resolution** | `<= 1024px` | `2048px` shared world-aligned packs (icons `256px`/`512px`) |
| **Per-Asset Materials** | `<= 8` unique material slots per prim | **Shared `M_FF_*` / `MI_FF_*` pool** (no arbitrary unique shaders) |

> **Warning:** If importing external Unity or glTF textures via `pack_sl_pbr_maps.py`, always pass `--flip-normal-y` and `--max-size 2048` for UE5 `NormalDX` parity.

## 2. Calibrated Shared `M_FF_*` Surface Targets
Verify under `ue5_aaa_lookdev_check.py` (Cycles `AgX` reflective studio + Torch/Rim stress panel):
- **Forged / Wrought Iron (`M_FF_WroughtIron`, `M_FF_MithrilSteel`):** Metallic `0.82–0.98`; Roughness `0.30–0.52` (forged iron) / `0.18–0.34` (steel) so highlights glint without mirror-chrome blowout.
- **Polished Brass & Weathered Copper (`M_FF_Brass`, `M_FF_Copper`):** Metallic `0.88–0.98`; Roughness `0.22–0.44`; warm yellow-gold / orange-brown specular reflection rather than grey diffuse plastic.
- **Timber & Warm Oak (`M_FF_WarmOak`, `M_FF_TimberPlanks`):** Metallic `0.0`; Roughness `0.58–0.84`; grain flows cleanly along long axis on `bm_beam` structural members.
- **Dressed Stone, Brick, Cobble & Basalt (`M_FF_DressedStone`, `M_FF_CastleBrick`, `M_FF_StoneCobble`, `M_FF_DarkBasalt`):** Metallic `0.0`; Roughness `0.68–0.92`; clear normal mortar/course depth and zero tiling stripes via `T_FF_MacroVariation_Linear`.
- **Leather & Canvas (`M_FF_Leather`, `M_FF_SailCanvas`):** Metallic `0.0`; Roughness `0.42–0.65` (oiled leather) / `0.78–0.94` (woven sail/roof cloth).
- **Emissive Glass, Forge Coals & Windows (`M_FF_EmberGlow`):** Controlled warm amber glow visible under Torch/Rim lighting without washing out surrounding metalwork.

## 3. Strict 2-ShaderMap Invariant & Future Vertex-Color Contact AO Upgrade
- Across all cooked platforms (`PCD3D_SM5`, `PCD3D_SM6`, `VULKAN_SM5`, `VULKAN_SM6`), FantisFactory must maintain **strictly `2` unique `ShaderMapHash`es**:
  1. Shared 5-sampler world-space anti-tiling opaque PBR master material
  2. Shared `M_FF_EmberGlow` emissive material
- Custom conveyor/pipe textures (e.g., `MI_FF_WoodRollerBelt_Mk1`, `MI_FF_IronRollerBelt_Mk2`, `MI_FF_CopperPipe_Mk1`) achieve **0 extra mod `ShaderMapHash`es** by parenting `UMaterialInstanceConstant`s directly to vanilla Satisfactory parent shaders.
- **Zero-ShaderMap Vertex-Color Polish Spec (optional Tier 0–9 upgrade):**
  - Bake procedural per-vertex **Crevice/Contact AO (`R`)** and **Convex Edge Wear (`G`)** into a mesh `Color` attribute (`FLOAT_COLOR` / `BYTE_COLOR`) inside `finalize_and_export_hero()`.
  - Consume `VertexColor.R` (darken joints/recesses by `~0.65–1.0x`) and `VertexColor.G` (subtle edge sheen/roughness delta) once in the shared opaque master shader -> upgrades shading richness across every static mesh simultaneously with **0 extra texture lookups and 0 extra ShaderMaps**.
