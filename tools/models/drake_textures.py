#!/usr/bin/env python3
"""Wingless Ground Drake (Mountain Dragon) & 3-Headed Hydra -> 4-Biome UE5 MM_Creature PBR sets.

Outputs in build/unity_drakes/out/ (git-ignored: derived from licensed third-party art):
  Shared per rig:
    T_FF_Drake_NormalDX.png, T_FF_Drake_AOMasks.png, T_FF_Drake_Refl.png, T_FF_Drake_ORM.png
    T_FF_Hydra_NormalDX.png, T_FF_Hydra_AOMasks.png, T_FF_Hydra_Refl.png, T_FF_Hydra_ORM.png
  4 Biome BaseColors per rig (preserving ivory teeth, claws, and bone highlights):
    T_FF_Drake_{Forest,RedForest,Desert,Aquatic}_BaseColor.png
    T_FF_Hydra_{Forest,RedForest,Desert,Aquatic}_BaseColor.png
"""
import os
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

PACK_ROOT = (
    "/mnt/Work/Unity Projects/My project/Assets/"
    "HeroicFantasyCreaturesFullPackVol1/Fantasy Lizards Pack"
)
OUT = "/mnt/Workspace/Antigravity/fantisfactory/build/unity_drakes/out"
os.makedirs(OUT, exist_ok=True)
SIZE = 2048

# Biome scale tint profiles: (scale_rgb_mult, shadow_tint_rgb, saturation_boost, brightness_gain)
BIOMES = {
    "Forest":    (np.array([0.42, 0.78, 0.36]), np.array([0.08, 0.16, 0.08]), 1.04, 0.96),
    "RedForest": (np.array([0.96, 0.28, 0.22]), np.array([0.16, 0.05, 0.05]), 1.06, 0.94),
    "Desert":    (np.array([1.06, 0.80, 0.46]), np.array([0.22, 0.15, 0.08]), 1.02, 1.00),
    "Aquatic":   (np.array([0.26, 0.70, 0.88]), np.array([0.05, 0.12, 0.20]), 1.06, 0.96),
}


def load_resized(path: str, mode: str) -> Image.Image:
    im = Image.open(path).convert(mode)
    if im.size != (SIZE, SIZE):
        im = im.resize((SIZE, SIZE), Image.LANCZOS)
    return im


def recolor_biome(bc_rgb_f32: np.ndarray, scale_mult: np.ndarray, shadow_tint: np.ndarray, sat_boost: float, gain: float) -> np.ndarray:
    """Recolor reptilian hide cleanly while keeping natural bone/ivory teeth, horns, claws, and earthy crevices."""
    lum = (bc_rgb_f32 * np.array([0.299, 0.587, 0.114])).sum(axis=-1, keepdims=True)
    mx = bc_rgb_f32.max(axis=-1, keepdims=True)
    mn = bc_rgb_f32.min(axis=-1, keepdims=True)
    sat = (mx - mn) / np.maximum(mx, 1e-4)

    # Preserve pale ivory/tan highlights (teeth, claws, bone horns, belly scales) and warm eyes
    bone_mask = np.clip((lum - 0.43) * 3.8, 0.0, 1.0) * np.clip(1.0 - sat * 1.1, 0.0, 1.0)
    eye_mask = np.clip((bc_rgb_f32[..., 0:1] - 0.50) * 3.0, 0.0, 1.0) * np.clip((sat - 0.35) * 3.0, 0.0, 1.0)
    # Keep dark crevices grounded in natural charcoal/earth tones so hide isn't flat neon
    crevice_mask = np.clip((0.18 - lum) * 6.0, 0.0, 0.55)
    keep_mask = np.clip(bone_mask * 0.82 + eye_mask * 0.75 + crevice_mask, 0.0, 0.88)

    shaped_lum = np.power(np.clip(lum * gain, 0.0, 1.0), 0.96)
    tinted = shaped_lum * scale_mult + (1.0 - shaped_lum) * shadow_tint * 0.32
    t_lum = (tinted * np.array([0.299, 0.587, 0.114])).sum(axis=-1, keepdims=True)
    tinted = t_lum + (tinted - t_lum) * sat_boost
    # Blend 22% of original weathered hide coloration back for realistic multi-tone variation
    tinted = tinted * 0.78 + bc_rgb_f32 * 0.22

    out = tinted * (1.0 - keep_mask) + bc_rgb_f32 * keep_mask
    return (np.clip(out, 0.0, 1.0) * 255.0).astype(np.uint8)


def process_rig(prefix: str, folder: str, base_name: str, emissive_name: str | None) -> None:
    tex_dir = os.path.join(PACK_ROOT, folder, "Textures")

    # 1. Normal: Unity OpenGL -> UE DirectX (invert Green)
    n = np.asarray(load_resized(os.path.join(tex_dir, f"T_{base_name}_Normal.png"), "RGB")).copy()
    n[..., 1] = 255 - n[..., 1]
    Image.fromarray(n).save(os.path.join(OUT, f"T_FF_{prefix}_NormalDX.png"))

    # 2. Occlusion + MetallicSmoothness -> Roughness & MM_Creature AOMasks / Refl
    ao = np.asarray(load_resized(os.path.join(tex_dir, f"T_{base_name}_Occlusion.png"), "L"))
    ms = np.asarray(load_resized(os.path.join(tex_dir, f"T_{base_name}_MetallicSmoothness.tga"), "RGBA"))
    metal = ms[..., 0]
    smooth = ms[..., 3]
    rough = np.clip(255 - smooth.astype(np.int32), 45, 230).astype(np.uint8)

    if emissive_name:
        em = np.asarray(load_resized(os.path.join(tex_dir, emissive_name), "RGB")).max(axis=-1)
    else:
        em = np.zeros_like(ao)

    zero = np.zeros_like(ao)
    alpha = np.full_like(ao, 255)
    Image.fromarray(np.dstack([ao, rough, metal])).save(os.path.join(OUT, f"T_FF_{prefix}_ORM.png"))
    Image.fromarray(np.dstack([ao, zero, zero, alpha])).save(os.path.join(OUT, f"T_FF_{prefix}_AOMasks.png"))
    Image.fromarray(np.dstack([metal, rough, em, alpha])).save(os.path.join(OUT, f"T_FF_{prefix}_Refl.png"))

    # 3. 4 Biome BaseColors
    bc_src = np.asarray(load_resized(os.path.join(tex_dir, f"T_{base_name}_BaseColor.png"), "RGB")).astype(np.float32) / 255.0
    for biome, (sm, sh, sat_b, gn) in BIOMES.items():
        bc_out = recolor_biome(bc_src, sm, sh, sat_b, gn)
        Image.fromarray(bc_out).save(os.path.join(OUT, f"T_FF_{prefix}_{biome}_BaseColor.png"))

    print(
        f"[{prefix}] Done: rough mean={rough.mean():.1f}, ao mean={ao.mean():.1f}, "
        f"emissive max={em.max()}, 4 biome BaseColors written."
    )


def main() -> None:
    process_rig("Drake", "Mountain Dragon", "MountainDragon", "T_MountainDragon_Emissive.tga")
    process_rig("Hydra", "Hydra", "Hydra", None)
    print("All Drake & Hydra textures written to", OUT)


if __name__ == "__main__":
    main()
