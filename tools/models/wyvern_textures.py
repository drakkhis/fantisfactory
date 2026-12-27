#!/usr/bin/env python3
"""Wyvern Hatchling & Wyvern Brood-Nest -> UE5 MM_Creature PBR texture builder.

Outputs in build/unity_wyverns/out/ (git-ignored):
  Mini Wyvern Hatchling (from Fantasy Lizards Pack/Wyvern):
    T_FF_WyvernHatchling_NormalDX.png
    T_FF_WyvernHatchling_AOMasks.png
    T_FF_WyvernHatchling_Refl.png
    T_FF_WyvernHatchling_ORM.png
    T_FF_WyvernHatchling_BaseColor.png         (Normal: warm bronze/amber wyvern)
    T_FF_WyvernHatchling_Elite_BaseColor.png   (Elite: charred crimson/obsidian wyvern)

  Wyvern Brood-Nest (2x2 UV-quadrant atlas built from CC0 bark, rock, leather + glowing egg fissures):
    UV Quadrant layout (Blender V=0 bottom, V=1 top):
      BL (U 0.0..0.5, V 0.0..0.5): Briarwood branches & curved thorns (bark_brown_01)
      BR (U 0.5..1.0, V 0.0..0.5): Mossy river stones & scorched rim rocks (Rock064)
      TL (U 0.0..0.5, V 0.5..1.0): Sculpted leathery Wyvern eggs with glowing ember veins (brown_leather + veins)
      TR (U 0.5..1.0, V 0.5..1.0): Dark mossy inner nest bedding & dry bone-ivory thorns
    Outputs:
      T_FF_WyvernNest_NormalDX.png
      T_FF_WyvernNest_AOMasks.png
      T_FF_WyvernNest_Refl.png
      T_FF_WyvernNest_ORM.png
      T_FF_WyvernNest_BaseColor.png            (Normal: mossy oak briars + amber-gold glowing eggs)
      T_FF_WyvernNest_Elite_BaseColor.png      (Elite: charred obsidian briars + magma-crimson glowing eggs)
"""
from __future__ import annotations

import os
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

REPO_ROOT = "/mnt/Workspace/Antigravity/fantisfactory"
WYVERN_TEX_DIR = (
    "/mnt/Work/Unity Projects/My project/Assets/"
    "HeroicFantasyCreaturesFullPackVol1/Fantasy Lizards Pack/Wyvern/Textures"
)
UE_READY = os.path.join(REPO_ROOT, "assets/textures/ue_ready")
OUT = os.path.join(REPO_ROOT, "build/unity_wyverns/out")
os.makedirs(OUT, exist_ok=True)


def load_resized(path: str, mode: str, size: int) -> Image.Image:
    im = Image.open(path).convert(mode)
    if im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    return im


def build_wyvern_hatchling_textures(size: int = 2048) -> None:
    # 1. Normal: Unity OpenGL -> UE DirectX (invert Green)
    n = np.asarray(load_resized(os.path.join(WYVERN_TEX_DIR, "T_Wyvern_Normal.png"), "RGB", size)).copy()
    n[..., 1] = 255 - n[..., 1]
    Image.fromarray(n).save(os.path.join(OUT, "T_FF_WyvernHatchling_NormalDX.png"))

    # 2. Occlusion + MetallicSmoothness + Emissive -> ORM / AOMasks / Refl
    ao = np.asarray(load_resized(os.path.join(WYVERN_TEX_DIR, "T_Wyvern_Occlusion.png"), "L", size))
    ms = np.asarray(load_resized(os.path.join(WYVERN_TEX_DIR, "T_Wyvern_MetallicSmoothness.tga"), "RGBA", size))
    metal = ms[..., 0]
    smooth = ms[..., 3]
    rough = np.clip(255 - smooth.astype(np.int32), 48, 228).astype(np.uint8)
    em = np.asarray(load_resized(os.path.join(WYVERN_TEX_DIR, "T_Wyvern_Emissive.tga"), "RGB", size)).max(axis=-1)

    zero = np.zeros_like(ao)
    alpha = np.full_like(ao, 255)
    Image.fromarray(np.dstack([ao, rough, metal])).save(os.path.join(OUT, "T_FF_WyvernHatchling_ORM.png"))
    Image.fromarray(np.dstack([ao, zero, zero, alpha])).save(os.path.join(OUT, "T_FF_WyvernHatchling_AOMasks.png"))
    Image.fromarray(np.dstack([metal, rough, em, alpha])).save(os.path.join(OUT, "T_FF_WyvernHatchling_Refl.png"))

    # 3. Normal BaseColor (keep rich bronze/earthy wyvern, slight warmth boost)
    bc_raw = np.asarray(load_resized(os.path.join(WYVERN_TEX_DIR, "T_Wyvern_Albedo.png"), "RGB", size)).astype(np.float32) / 255.0
    bc_normal = np.clip(bc_raw * np.array([1.04, 0.98, 0.90]), 0.0, 1.0)
    Image.fromarray((bc_normal * 255.0).astype(np.uint8)).save(
        os.path.join(OUT, "T_FF_WyvernHatchling_BaseColor.png")
    )

    # 4. Elite BaseColor (charred obsidian/crimson scales, preserving teeth/horns/eyes)
    lum = (bc_raw * np.array([0.299, 0.587, 0.114])).sum(axis=-1, keepdims=True)
    mx = bc_raw.max(axis=-1, keepdims=True)
    mn = bc_raw.min(axis=-1, keepdims=True)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    bone_mask = np.clip((lum - 0.45) * 3.5, 0.0, 1.0) * np.clip(1.0 - sat * 1.1, 0.0, 1.0)
    em_mask = (em.astype(np.float32) / 255.0)[..., None]
    keep = np.clip(bone_mask * 0.75 + em_mask * 0.9, 0.0, 0.92)

    elite_tint = np.power(np.clip(lum * 0.88, 0.0, 1.0), 1.08) * np.array([0.92, 0.24, 0.18]) + (1.0 - lum) * np.array([0.07, 0.03, 0.04])
    bc_elite = np.clip(elite_tint * (1.0 - keep) + bc_raw * keep, 0.0, 1.0)
    # Boost emissive glow pixels to fiery orange-gold
    bc_elite = np.clip(bc_elite + em_mask * np.array([0.8, 0.25, 0.05]), 0.0, 1.0)
    Image.fromarray((bc_elite * 255.0).astype(np.uint8)).save(
        os.path.join(OUT, "T_FF_WyvernHatchling_Elite_BaseColor.png")
    )
    print(f"[WyvernHatchling] Textures written (rough mean={rough.mean():.1f}, em max={em.max()}).")


def make_egg_fissure_field(q: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate organic reptilian egg scales & branching luminous ember fissures on a (q, q) tile."""
    rng = np.random.default_rng(4207)
    yy, xx = np.mgrid[0:q, 0:q].astype(np.float32) / float(q)

    # Periodic cellular Voronoi-like distance via wrapped seed points for organic egg-shell plates & veins
    n_pts = 48
    px = rng.uniform(0.0, 1.0, n_pts).astype(np.float32)
    py = rng.uniform(0.0, 1.0, n_pts).astype(np.float32)

    d1 = np.full((q, q), 1e9, dtype=np.float32)
    d2 = np.full((q, q), 1e9, dtype=np.float32)
    for cx, cy in zip(px, py):
        dx = np.abs(xx - cx)
        dx = np.minimum(dx, 1.0 - dx)
        dy = np.abs(yy - cy)
        dy = np.minimum(dy, 1.0 - dy)
        dist = np.sqrt(dx * dx + dy * dy)
        closer = dist < d1
        d2 = np.where(closer, d1, np.minimum(d2, dist))
        d1 = np.where(closer, dist, d1)

    edge = d2 - d1  # 0 right on fissure seam
    # Subtle multi-scale organic ridge wobble
    wobble = (
        0.5 * np.sin(2.0 * np.pi * (xx * 5.0 + yy * 3.0))
        + 0.3 * np.cos(2.0 * np.pi * (xx * 9.0 - yy * 7.0))
        + 0.2 * np.sin(2.0 * np.pi * (xx * 17.0 + yy * 13.0))
    )
    edge_w = np.clip(edge + wobble * 0.004, 0.0, 1.0)

    # Fine bright crack core + wider warm subsurface glow halo
    vein_core = np.clip(1.0 - edge_w / 0.011, 0.0, 1.0) ** 1.7
    vein_halo = np.clip(1.0 - edge_w / 0.038, 0.0, 1.0) ** 2.2
    # Fade veins gently near very bottom & top poles so eggs look grounded in the nest
    lat_mask = np.clip(np.sin(np.pi * yy) * 1.35, 0.15, 1.0)
    vein_core *= lat_mask
    vein_halo *= lat_mask

    # Organic egg bump height (rounded scale plates recessed along fissures)
    scale_bump = np.clip(1.0 - d1 * 5.5, 0.0, 1.0) * 0.45 - vein_core * 0.65
    return vein_core, vein_halo, scale_bump


def bump_to_dx_normal_blend(base_nm_u8: np.ndarray, height: np.ndarray, strength: float = 2.4) -> np.ndarray:
    """Blend procedural height derivatives into an existing DirectX normal map (+Y down)."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    bn = base_nm_u8.astype(np.float32) / 127.5 - 1.0
    nx = bn[..., 0] - gx
    ny = bn[..., 1] - gy  # DX: +Y points down (increasing row index)
    nz = np.maximum(bn[..., 2], 0.15)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.dstack([nx * inv_len, ny * inv_len, nz * inv_len])
    return np.clip((out * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)


def build_wyvern_nest_textures(size: int = 2048) -> None:
    q = size // 2  # 1024 per quadrant

    def load_pack(pack: str):
        bc = np.asarray(load_resized(os.path.join(UE_READY, pack, f"T_{pack}_BaseColor.png"), "RGB", q)).astype(np.float32) / 255.0
        nm = np.asarray(load_resized(os.path.join(UE_READY, pack, f"T_{pack}_NormalDX.png"), "RGB", q))
        orm = np.asarray(load_resized(os.path.join(UE_READY, pack, f"T_{pack}_ORM.png"), "RGB", q))
        return bc, nm, orm

    bark_bc, bark_nm, bark_orm = load_pack("bark_brown_01")
    rock_bc, rock_nm, rock_orm = load_pack("Rock064")
    leath_bc, leath_nm, leath_orm = load_pack("brown_leather")

    yy, xx = np.mgrid[0:q, 0:q].astype(np.float32) / float(q)
    moss_noise = np.clip(
        0.5 + 0.35 * np.sin(2.0 * np.pi * (xx * 3.0 + yy * 2.0)) * np.cos(2.0 * np.pi * (xx * 5.0 - yy * 4.0))
        + 0.25 * np.sin(2.0 * np.pi * (xx * 11.0 + yy * 9.0)),
        0.0,
        1.0,
    )[..., None]

    # --- Quadrant TL (PIL rows 0..q, cols 0..q -> Blender V 0.5..1.0, U 0.0..0.5): Wyvern Eggs ---
    vein_core, vein_halo, egg_bump = make_egg_fissure_field(q)
    egg_nm = bump_to_dx_normal_blend(leath_nm, egg_bump, strength=3.0)
    egg_ao = np.clip(leath_orm[..., 0].astype(np.float32) * (1.0 - 0.35 * vein_core), 60, 255).astype(np.uint8)
    egg_rough = np.clip(leath_orm[..., 1].astype(np.float32) * 0.82 - vein_core * 75.0, 52, 215).astype(np.uint8)
    egg_metal = np.zeros((q, q), dtype=np.uint8)
    egg_em = np.clip((vein_core * 245.0 + vein_halo * 75.0), 0, 255).astype(np.uint8)

    # Normal egg: deep olive-bronze mottled reptile shell + warm amber-gold veins
    egg_bc_norm = leath_bc * np.array([0.74, 0.72, 0.56]) * (0.82 + 0.32 * moss_noise)
    egg_bc_norm = np.clip(
        egg_bc_norm * (1.0 - vein_halo[..., None] * 0.55)
        + vein_halo[..., None] * np.array([0.88, 0.42, 0.08])
        + vein_core[..., None] * np.array([1.00, 0.80, 0.28]),
        0.0,
        1.0,
    )
    # Elite egg: volcanic obsidian shell + intense crimson-magma veins
    egg_bc_elite = leath_bc * np.array([0.28, 0.22, 0.24])
    egg_bc_elite = np.clip(
        egg_bc_elite * (1.0 - vein_halo[..., None] * 0.65)
        + vein_halo[..., None] * np.array([0.92, 0.14, 0.06])
        + vein_core[..., None] * np.array([1.00, 0.46, 0.12]),
        0.0,
        1.0,
    )

    # --- Quadrant TR (PIL rows 0..q, cols q..size -> Blender V 0.5..1.0, U 0.5..1.0): Dark Bedding + Bone Tips ---
    # Lower half of TR: dark damp twig/moss bedding; upper half: weathered bone-ivory thorn tips
    bone_blend = np.clip((0.55 - yy) * 6.0, 0.0, 1.0)[..., None]  # top rows = bone tips
    bed_norm = bark_bc * np.array([0.46, 0.52, 0.38]) * (0.75 + 0.35 * moss_noise)
    bone_col = rock_bc * np.array([1.10, 1.02, 0.86])
    tr_bc_norm = np.clip(bed_norm * (1.0 - bone_blend) + bone_col * bone_blend, 0.0, 1.0)
    bed_elite = bark_bc * np.array([0.26, 0.20, 0.22])
    bone_elite = rock_bc * np.array([0.82, 0.68, 0.60])
    tr_bc_elite = np.clip(bed_elite * (1.0 - bone_blend) + bone_elite * bone_blend, 0.0, 1.0)
    tr_nm = bark_nm.copy()
    tr_ao = bark_orm[..., 0]
    tr_rough = np.clip(bark_orm[..., 1].astype(np.int32), 140, 238).astype(np.uint8)
    tr_metal = np.zeros((q, q), dtype=np.uint8)
    tr_em = np.zeros((q, q), dtype=np.uint8)

    # --- Quadrant BL (PIL rows q..size, cols 0..q -> Blender V 0.0..0.5, U 0.0..0.5): Briarwood Branches & Petals ---
    briar_bc_norm = np.clip(
        bark_bc * np.array([0.62, 0.56, 0.44]) + moss_noise * np.array([0.04, 0.09, 0.02]),
        0.0,
        1.0,
    )
    briar_bc_elite = np.clip(
        bark_bc * np.array([0.30, 0.24, 0.26]) + moss_noise * np.array([0.06, 0.015, 0.01]),
        0.0,
        1.0,
    )
    briar_nm = bark_nm
    briar_ao = bark_orm[..., 0]
    briar_rough = np.clip(bark_orm[..., 1].astype(np.int32), 155, 240).astype(np.uint8)
    briar_metal = np.zeros((q, q), dtype=np.uint8)
    briar_em = np.zeros((q, q), dtype=np.uint8)

    # --- Quadrant BR (PIL rows q..size, cols q..size -> Blender V 0.0..0.5, U 0.5..1.0): Basal Stones ---
    stone_bc_norm = np.clip(
        rock_bc * np.array([0.68, 0.72, 0.62]) + moss_noise * np.array([0.04, 0.11, 0.03]),
        0.0,
        1.0,
    )
    stone_bc_elite = np.clip(
        rock_bc * np.array([0.32, 0.28, 0.30]) + moss_noise * np.array([0.05, 0.015, 0.01]),
        0.0,
        1.0,
    )
    stone_nm = rock_nm
    stone_ao = rock_orm[..., 0]
    stone_rough = np.clip(rock_orm[..., 1].astype(np.int32), 145, 235).astype(np.uint8)
    stone_metal = np.zeros((q, q), dtype=np.uint8)
    stone_em = np.zeros((q, q), dtype=np.uint8)

    def stitch(tl, tr, bl, br):
        return np.vstack([np.hstack([tl, tr]), np.hstack([bl, br])])

    bc_norm_full = (stitch(egg_bc_norm, tr_bc_norm, briar_bc_norm, stone_bc_norm) * 255.0).astype(np.uint8)
    bc_elite_full = (stitch(egg_bc_elite, tr_bc_elite, briar_bc_elite, stone_bc_elite) * 255.0).astype(np.uint8)
    nm_full = stitch(egg_nm, tr_nm, briar_nm, stone_nm)
    ao_full = stitch(egg_ao, tr_ao, briar_ao, stone_ao)
    rough_full = stitch(egg_rough, tr_rough, briar_rough, stone_rough)
    metal_full = stitch(egg_metal, tr_metal, briar_metal, stone_metal)
    em_full = stitch(egg_em, tr_em, briar_em, stone_em)

    zero = np.zeros_like(ao_full)
    alpha = np.full_like(ao_full, 255)
    Image.fromarray(bc_norm_full).save(os.path.join(OUT, "T_FF_WyvernNest_BaseColor.png"))
    Image.fromarray(bc_elite_full).save(os.path.join(OUT, "T_FF_WyvernNest_Elite_BaseColor.png"))
    Image.fromarray(nm_full).save(os.path.join(OUT, "T_FF_WyvernNest_NormalDX.png"))
    Image.fromarray(np.dstack([ao_full, rough_full, metal_full])).save(os.path.join(OUT, "T_FF_WyvernNest_ORM.png"))
    Image.fromarray(np.dstack([ao_full, zero, zero, alpha])).save(os.path.join(OUT, "T_FF_WyvernNest_AOMasks.png"))
    Image.fromarray(np.dstack([metal_full, rough_full, em_full, alpha])).save(os.path.join(OUT, "T_FF_WyvernNest_Refl.png"))
    print(f"[WyvernNest] 2K atlas textures written (rough mean={rough_full.mean():.1f}, em max={em_full.max()}).")


def main() -> None:
    build_wyvern_hatchling_textures(2048)
    build_wyvern_nest_textures(2048)
    print("All Wyvern Nest & Hatchling textures written to", OUT)


if __name__ == "__main__":
    main()
