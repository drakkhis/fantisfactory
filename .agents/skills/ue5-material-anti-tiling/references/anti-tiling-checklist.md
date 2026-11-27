# UE5 Material Anti-Tiling Checklist

Use this quick audit when reviewing or generating an Unreal Engine 5 material graph or material spec:

- [ ] **Master / Instance split:** Shared graph logic lives in a Master Material with exposed parameters (`MaterialInstanceConstant` overrides used for surface tuning).
- [ ] **Channel packing:** Masks or `ORM` (`R = Ambient Occlusion`, `G = Roughness`, `B = Metallic`) channels are packed cleanly to reduce texture samples.
- [ ] **Macro breakup:** Broad low-frequency variation (tint shifts, wear patches, roughness modulation) disrupts repeating tile grids.
- [ ] **Distance blending:** Close-up micro detail transitions smoothly with camera distance (`PixelDepth` / `CameraDepthFade` / distance blend) to prevent distant noise or moire.
- [ ] **Pattern-safe UV strategy:** Stochastic/cell UV breakup is limited to non-grid organic/weathered surfaces; structured surfaces keep pattern alignment intact.
- [ ] **Roughness range:** Effective roughness stays in a realistic range rather than flat `0.0` or `1.0`.
- [ ] **Performance sanity:** Texture sample count and material complexity fit the target scene without redundant lookups.
- [ ] **Shared samplers:** `Shared: Wrap` sampler source used on multi-sample anti-tiling graphs.
- [ ] **Normal orientation preserved:** Tangent-space XY counter-rotated if UVs rotate; `BlendAngleCorrectedNormals` used for layered normals.
- [ ] **FantisFactory shader safety respected:** No custom `BLEND_Masked`/belt master duplicates; `ShaderAssetInfo` checked if a new Master Material was introduced.
