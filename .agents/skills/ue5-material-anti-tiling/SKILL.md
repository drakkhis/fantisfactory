---
name: ue5-material-anti-tiling
description: Creates and refines Unreal Engine 5 materials, material functions, and texturing setups to eliminate visible tiling and repetition. Use when building or auditing UE5 master materials, material instances, HLSL custom nodes, texture bombing, macro/micro variation, distance blending, or world-aligned/triplanar mapping.
---

# ue5-material-anti-tiling

## Summary

Guides Antigravity to design Unreal Engine 5 materials and texturing graphs that avoid repetitive grid patterns and obvious UV tiling while respecting shader texture-sample and instruction budgets.

## When to Use

* Creating or updating UE5 Master Materials, Material Instances, or reusable Material Functions for terrain, rock, concrete, wood, metal, or architecture.
* Fixing repetitive texture tiles, visible seam grids, or high-frequency moire/noise in the distance.
* Adding macro/micro surface variation, distance blending, world-aligned or triplanar mapping, or texture bombing to UE5 materials.
* Auditing material graphs for texture sample counts, parameter exposure, and channel packing (`ORM`).

## Steps

1. **Establish a scalable Master Material and parameter structure**
   * Build a parameterized Master Material with exposed scalar and vector parameters (tiling scales, roughness min/max, macro tint/strength, distance blend start/end) and derive Material Instances for specific surfaces rather than duplicating shader graphs.
   * Pack channel-based maps cleanly (`Occlusion`, `Roughness`, `Metallic` in `ORM` or similar packed textures) and set `Sampler Source = Shared: Wrap` on texture samplers in multi-sample anti-tiling graphs so triplanar, macro/micro, or texture-bombing setups stay within the 16-sampler limit.

2. **Break repetitive patterns with multi-scale variation**
   * Layer macro variation (broad color shifts, dirt/stain patches, or large-scale roughness modulation across world/object space) over repeating base maps so large surfaces do not read as uniform tiles.
   * Use distance-based blending (`PixelDepth` or camera distance driving `CameraDepthFade` or a smooth `SmoothStep` / `LinearInterpolate` alpha) to transition between crisp close-up detail and broader mid/far surface breakup without harsh bands or distant noise.

3. **Apply targeted anti-tiling techniques based on surface type**
   * Prefer UE5's built-in Material Functions (`WorldAlignedTexture`, `WorldAlignedNormal`, `CameraDepthFade`, `Texture_Bombing`) as building blocks before writing custom HLSL nodes.
   * For organic, soil, stone, foliage, or weathered surfaces without strict grid alignment, use stochastic/cell-based UV breakup or `Texture_Bombing` with smooth blend transitions. Whenever UVs are rotated per cell, counter-rotate the tangent-space normal XY vectors by the inverse angle so lighting stays physically consistent, and use `BlendAngleCorrectedNormals` when layering detail normals.
   * For structured or architectural surfaces (brick, tile, paneling, trim) where cell-randomization would break pattern alignment, use macro modulation, vertex paint/masks, or localized decals instead of scrambling UVs.
   * Use world-aligned or triplanar projection where UV stretching or angled geometry causes distortion, keeping sample counts in check for multi-axis blends.

4. **Tune PBR response and grounding in context**
   * Map `Roughness` through realistic ranges (for example, `0.15` to `0.85` rather than flat `0.0` or `1.0`) with variation tied to surface wear or moisture so highlights read naturally.
   * Support contact/grounding transitions (such as vertex color masks, height/slope blending, or decals) so props and surfaces sit naturally in the scene rather than looking pasted on.

5. **Verify across close, mid, and wide views**
   * Check material appearance in Material Instance previews and in-scene views across close-up detail, mid-range surfaces, and wider camera angles, and review against [anti-tiling-checklist.md](./references/anti-tiling-checklist.md).
   * Confirm there are no hard UV seams, stretched projections, broken rotated normals, crushed blacks/blown highlights, or excessive shader complexity before concluding.

## FantisFactory Project Constraints

* Defer to [fantisfactory-asset-pipeline](../fantisfactory-asset-pipeline/SKILL.md) for Satisfactory 1.2+ (`UE 5.6.1-CSS`) constraints: **never** duplicate `MM_ConveyorBelt` or author custom `BLEND_Masked` / custom-HLSL spline-deform master materials (causes fatal D3D12 PSO mismatch crashes).
* Keep textures aligned with FantisFactory's `ORM` (`R=AO, G=Roughness, B=Metallic`) + `NormalDX` conventions, prefer `MaterialInstance` overrides or opaque PBR masters to avoid shader bloat, and audit `ShaderAssetInfo` whenever adding a new Master Material.

## Gotchas

* Randomizing UV offsets or rotations blindly on brick, tile, or patterned trim breaks structural alignment and creates obvious seams; rotating UVs without counter-rotating normal XY vectors breaks shading.
* Leaving texture samplers at `From Texture Asset` in multi-tap triplanar or bombing graphs quickly hits the 16-sampler limit (`Shared: Wrap` avoids this).
* Stacking triplanar projections on every channel for every prop multiplies texture samples and can hurt frame times.
* Relying on high-frequency detail alone without macro breakup leaves large surfaces looking repetitive from medium or far distances, while flat roughness near `0.0` or `1.0` looks artificial under UE5 lighting.
