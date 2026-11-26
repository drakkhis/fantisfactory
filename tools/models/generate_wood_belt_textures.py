#!/usr/bin/env python3
"""
Generate a 2048x2048 PBR texture atlas (BaseColor, NormalDX, MREO) for the
Tier 0/1 Mk.1 Wooden Roller Belt matching Satisfactory's MM_ConveyorBelt layout:

  - Left half (U in [0.0, 0.5], stationary):
      U in [0.000, 0.375] (x=0..767):   Warm aged oak timber beams & crossbars
      U in [0.375, 0.500] (x=768..1023): Wrought-iron side straps & dome rivets
  - Right half (U in [0.5, 1.0], scrolling):
      8 seamless horizontal cylindrical oak dowel rollers per 2.0m segment,
      with wood grain running across the axle width, shadowed slots between dowels,
      and wrought-iron end collars where rollers meet side beams.

Alpha in BaseColor is locked to 255 (opaque/unpainted in MM_ConveyorBelt) so
FICSIT default orange paint swatches never wash out the medieval oak wood.
MREO channels: R=Metallic, G=Roughness, B=EmissiveMask(0), A=AO.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
WOOD_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "brown_planks_03"
IRON_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "metal_plate"
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wood_roller_belt"

SIZE = 2048


def _load_rgb(path: Path, size: int = SIZE) -> np.ndarray:
    im = Image.open(path).convert("RGB").resize((size, size), Image.Resampling.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


def _tint_warm_oak(bc: np.ndarray, brightness: float = 1.0) -> np.ndarray:
    """Shift weathered grey-brown planks toward warm frontier oak."""
    tinted = bc.copy()
    tinted[..., 0] = np.clip(bc[..., 0] * 1.24 * brightness + 0.04, 0.0, 1.0)
    tinted[..., 1] = np.clip(bc[..., 1] * 0.98 * brightness + 0.015, 0.0, 1.0)
    tinted[..., 2] = np.clip(bc[..., 2] * 0.68 * brightness, 0.0, 1.0)
    return tinted


def _blend_normals_dx(base_n: np.ndarray, detail_n: np.ndarray, detail_weight: float = 0.55) -> np.ndarray:
    """Blend two [0..1] DirectX normal maps using Reoriented/UDN partial-derivative blend."""
    b = base_n * 2.0 - 1.0
    d = detail_n * 2.0 - 1.0
    nx = b[..., 0] + d[..., 0] * detail_weight
    ny = b[..., 1] + d[..., 1] * detail_weight
    nz = np.maximum(b[..., 2], 0.15)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    wood_bc = _load_rgb(WOOD_DIR / "T_brown_planks_03_BaseColor.png")
    wood_n = _load_rgb(WOOD_DIR / "T_brown_planks_03_NormalDX.png")
    wood_orm = _load_rgb(WOOD_DIR / "T_brown_planks_03_ORM.png")

    iron_bc = _load_rgb(IRON_DIR / "T_metal_plate_BaseColor.png")
    iron_n = _load_rgb(IRON_DIR / "T_metal_plate_NormalDX.png")
    iron_orm = _load_rgb(IRON_DIR / "T_metal_plate_ORM.png")

    bc_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    bc_out[..., 3] = 1.0  # Alpha=255 -> unpainted mask in MM_ConveyorBelt

    n_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    n_out[..., 0] = 0.5
    n_out[..., 1] = 0.5
    n_out[..., 2] = 1.0

    mreo_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    mreo_out[..., 2] = 0.0  # B = EmissiveMask (0 = no self-glow)
    mreo_out[..., 3] = 1.0  # A = AO

    # ------------------------------------------------------------------
    # 1. Left-Top-3/4 Strip (x = 0..767): Warm Oak Timber Side Beams
    # ------------------------------------------------------------------
    oak_bc = _tint_warm_oak(wood_bc[:, :768, :], brightness=1.08)
    bc_out[:, :768, :3] = oak_bc
    n_out[:, :768, :] = wood_n[:, :768, :]
    mreo_out[:, :768, 0] = 0.0  # Non-metallic wood
    mreo_out[:, :768, 1] = np.clip(wood_orm[:, :768, 1] * 0.92, 0.45, 0.95)
    mreo_out[:, :768, 3] = wood_orm[:, :768, 0]

    # ------------------------------------------------------------------
    # 2. Iron Hardware Strip (x = 768..1023): Dark Wrought Iron + Rivets
    # ------------------------------------------------------------------
    iron_dark_bc = np.clip(iron_bc[:, :256, :] * 0.72, 0.0, 1.0)
    iron_patch_n = iron_n[:, :256, :].copy()
    iron_patch_ao = iron_orm[:, :256, 0].copy()
    iron_patch_r = np.clip(iron_orm[:, :256, 1], 0.35, 0.75)

    # Stamp 4 pairs of dome rivet heads evenly along y
    yy, xx = np.mgrid[0:SIZE, 0:256].astype(np.float32)
    for ry in (192.0, 448.0, 704.0, 960.0, 1216.0, 1472.0, 1728.0, 1984.0):
        for rx in (72.0, 184.0):
            dx = (xx - rx) / 26.0
            dy = (yy - ry) / 26.0
            r2 = dx * dx + dy * dy
            mask = r2 < 1.0
            if np.any(mask):
                nz = np.sqrt(np.maximum(0.0, 1.0 - r2[mask]))
                # DirectX normal: +X right, -Y up (so bottom pixel has negative G)
                rnx = np.clip(0.5 + 0.48 * dx[mask], 0.0, 1.0)
                rny = np.clip(0.5 - 0.48 * dy[mask], 0.0, 1.0)
                rnz = np.clip(0.5 + 0.5 * nz, 0.0, 1.0)
                iron_patch_n[mask, 0] = rnx
                iron_patch_n[mask, 1] = rny
                iron_patch_n[mask, 2] = rnz
                iron_dark_bc[mask] = np.clip(iron_dark_bc[mask] * 1.18, 0.0, 1.0)
            ring = (r2 >= 0.92) & (r2 < 1.55)
            iron_patch_ao[ring] *= 0.65
            iron_dark_bc[ring] *= 0.65

    bc_out[:, 768:1024, :3] = iron_dark_bc
    n_out[:, 768:1024, :] = iron_patch_n
    mreo_out[:, 768:1024, 0] = 0.88  # Metallic iron
    mreo_out[:, 768:1024, 1] = iron_patch_r
    mreo_out[:, 768:1024, 3] = iron_patch_ao

    # ------------------------------------------------------------------
    # 3. Right Half (x = 1024..2047): 100%-Opaque Seamless 512px Periodic
    #    Turned-Oak Roller Drum Texture (tiled 4x vertically -> dV = 0.25)
    # ------------------------------------------------------------------
    # Extract clean single-plank solid-oak grain band (x=48..304 stays inside plank #1)
    # and rotate 90 deg so wood grain runs along X (the roller axle).
    plank_strip_bc = _tint_warm_oak(wood_bc[:, 48:304, :], brightness=1.12)
    plank_strip_n = wood_n[:, 48:304, :]
    plank_strip_orm = wood_orm[:, 48:304, :]
    rot_strip_bc = np.rot90(plank_strip_bc, k=1)  # shape (256, 2048, 3)
    rot_strip_n_raw = np.rot90(plank_strip_n, k=1)
    rot_strip_n = np.stack([1.0 - rot_strip_n_raw[..., 1], rot_strip_n_raw[..., 0], rot_strip_n_raw[..., 2]], axis=-1)
    rot_strip_orm = np.rot90(plank_strip_orm, k=1)

    tile_h = 512
    tile_w = 1024
    fade_h = 48
    strip_h = 176  # 4 strips * (176 - 48) = 512 exact vertical cycle with 48px overlap
    stride_h = strip_h - fade_h

    tile_bc = np.zeros((tile_h, tile_w, 3), dtype=np.float32)
    tile_n_vec = np.zeros((tile_h, tile_w, 3), dtype=np.float32)
    tile_orm = np.zeros((tile_h, tile_w, 3), dtype=np.float32)
    tile_w_acc = np.zeros((tile_h, 1, 1), dtype=np.float32)

    # Tent weights with 48px cosine ramps so strips cross-fade seamlessly modulo tile_h
    w_1d = np.ones((strip_h,), dtype=np.float32)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, fade_h, dtype=np.float32))
    w_1d[:fade_h] = ramp
    w_1d[-fade_h:] = ramp[::-1]

    sw = rot_strip_bc.shape[1]
    for s in range(4):
        src_x0 = (s * 293) % (sw - tile_w)
        crop_bc = rot_strip_bc[40 : 40 + strip_h, src_x0 : src_x0 + tile_w]
        crop_n = rot_strip_n[40 : 40 + strip_h, src_x0 : src_x0 + tile_w] * 2.0 - 1.0
        crop_orm = rot_strip_orm[40 : 40 + strip_h, src_x0 : src_x0 + tile_w]
        if s % 2 == 1:
            crop_bc = crop_bc[::-1, :, :]
            crop_n = crop_n[::-1, :, :].copy()
            crop_n[..., 1] = -crop_n[..., 1]  # Preserve DirectX -Y sign under vertical mirror
            crop_orm = crop_orm[::-1, :, :]

        y_indices = (np.arange(strip_h) + s * stride_h) % tile_h
        w_slice = w_1d[:, None, None]
        tile_bc[y_indices] += crop_bc * w_slice
        tile_n_vec[y_indices] += crop_n * w_slice
        tile_orm[y_indices] += crop_orm * w_slice
        tile_w_acc[y_indices] += w_slice

    tile_bc /= tile_w_acc
    tile_orm /= tile_w_acc
    n_len = np.sqrt(np.sum(tile_n_vec * tile_n_vec, axis=-1, keepdims=True) + 1e-8)
    tile_n = np.clip((tile_n_vec / n_len) * 0.5 + 0.5, 0.0, 1.0)

    # Divide 512px circumference into 6 wooden stave bands (~85.33px each)
    num_staves = 6
    stave_px = tile_h / float(num_staves)
    y_tile = np.arange(tile_h, dtype=np.float32)[:, None]
    stave_phase = (y_tile / float(tile_h)) * num_staves  # [0, 6)
    stave_idx = np.floor(stave_phase).astype(np.int32) % num_staves
    frac = stave_phase - np.floor(stave_phase)  # [0, 1)

    stave_tones = np.array([1.03, 0.93, 1.06, 0.95, 1.02, 0.92], dtype=np.float32)
    tile_bc = np.clip(tile_bc * stave_tones[stave_idx][:, :, None], 0.0, 1.0)

    # Crisp narrow stave grooves (~5px total width) with darkened BC/AO & beveled DX Y-normal
    signed_frac = np.where(frac < 0.5, frac, frac - 1.0)  # + below groove, - above groove
    dist_px = np.abs(signed_frac) * stave_px
    groove_half_w = 2.6
    groove_factor = np.clip(1.0 - dist_px / groove_half_w, 0.0, 1.0)
    groove_smooth = 0.5 - 0.5 * np.cos(np.pi * groove_factor)

    bc_groove_mul = 1.0 - 0.38 * groove_smooth  # 0.62x at groove center
    ao_groove_mul = 1.0 - 0.42 * groove_smooth  # 0.58x at groove center
    tile_bc = tile_bc * bc_groove_mul[:, :, None]
    tile_ao = np.clip(tile_orm[..., 0] * ao_groove_mul, 0.0, 1.0)
    tile_m = np.zeros((tile_h, tile_w), dtype=np.float32)
    tile_r = np.clip(tile_orm[..., 1] * 0.92, 0.40, 0.88)

    # Groove bevel DirectX Y-normal: just below groove (+signed_frac) faces UP (+green in DX)
    bevel_strength = np.where((dist_px > 0.15) & (dist_px < groove_half_w), np.sin(np.pi * groove_factor), 0.0)
    bevel_ny = np.where(signed_frac >= 0.0, 0.65, -0.65) * bevel_strength
    bevel_nz = np.sqrt(np.maximum(0.25, 1.0 - bevel_ny * bevel_ny))
    bevel_n_1d = np.stack(
        [
            np.full_like(bevel_ny, 0.5),
            np.clip(bevel_ny * 0.5 + 0.5, 0.0, 1.0),
            np.clip(bevel_nz * 0.5 + 0.5, 0.0, 1.0),
        ],
        axis=-1,
    )
    bevel_n = np.broadcast_to(bevel_n_1d, (tile_h, tile_w, 3)).copy()
    tile_n = _blend_normals_dx(tile_n, bevel_n, 0.85)

    # Subtle center cargo-lane wear (x_local in [200, 824)): +5% BaseColor, -0.08 roughness
    x_local = np.arange(tile_w, dtype=np.float32)[None, :]
    wear_l = np.clip((x_local - 184.0) / 32.0, 0.0, 1.0)
    wear_r = np.clip((840.0 - x_local) / 32.0, 0.0, 1.0)
    wear_mask = 0.5 - 0.5 * np.cos(np.pi * np.minimum(wear_l, wear_r))
    tile_bc = np.clip(tile_bc * (1.0 + 0.05 * wear_mask[:, :, None]), 0.0, 1.0)
    tile_r = np.clip(tile_r - 0.08 * wear_mask, 0.35, 0.90)

    # Forged wrought-iron end collars at x_local < 44 and x_local >= 980 + chamfer seam
    collar_iron_bc = np.tile(iron_dark_bc[:tile_h, :, :], (1, 4, 1))
    collar_iron_n = np.tile(iron_n[:tile_h, :256, :], (1, 4, 1))
    collar_iron_ao = np.tile(iron_orm[:tile_h, :256, 0], (1, 4))

    collar_mask = np.zeros((tile_h, tile_w), dtype=bool)
    collar_mask[:, :44] = True
    collar_mask[:, 980:] = True
    tile_bc[collar_mask] = collar_iron_bc[collar_mask]
    tile_n[collar_mask] = collar_iron_n[collar_mask]
    tile_m[collar_mask] = 0.88
    tile_r[collar_mask] = 0.42
    tile_ao[collar_mask] = collar_iron_ao[collar_mask]

    # Chamfer seam between oak drum and wrought-iron collars
    seam_mask = np.zeros((tile_h, tile_w), dtype=bool)
    seam_mask[:, 44:50] = True
    seam_mask[:, 974:980] = True
    tile_bc[seam_mask] *= 0.62
    tile_ao[seam_mask] *= 0.62

    # 4 embossed dome rivets per collar (y = 64, 192, 320, 448; rx = 22, 1002)
    yy_t, xx_t = np.mgrid[0:tile_h, 0:tile_w].astype(np.float32)
    for ry in (64.0, 192.0, 320.0, 448.0):
        for rx in (22.0, 1002.0):
            dx = (xx_t - rx) / 11.0
            dy = (yy_t - ry) / 11.0
            r2 = dx * dx + dy * dy
            rmask = r2 < 1.0
            if np.any(rmask):
                nz_r = np.sqrt(np.maximum(0.0, 1.0 - r2[rmask]))
                tile_n[rmask, 0] = np.clip(0.5 + 0.48 * dx[rmask], 0.0, 1.0)
                tile_n[rmask, 1] = np.clip(0.5 - 0.48 * dy[rmask], 0.0, 1.0)
                tile_n[rmask, 2] = np.clip(0.5 + 0.50 * nz_r, 0.0, 1.0)
                tile_bc[rmask] = np.clip(tile_bc[rmask] * 1.24, 0.0, 1.0)
                tile_r[rmask] = 0.36
            ring = (r2 >= 0.90) & (r2 < 1.48)
            tile_ao[ring] *= 0.65
            tile_bc[ring] *= 0.65

    # Tile the 512x1024 drum tile 4x vertically to fill the 2048x1024 right half
    bc_out[:, 1024:, :3] = np.tile(tile_bc, (4, 1, 1))
    bc_out[:, :, 3] = 1.0  # Lock Alpha=255 everywhere so vanilla MI never orange-tints oak
    n_out[:, 1024:, :] = np.tile(tile_n, (4, 1, 1))
    mreo_out[:, 1024:, 0] = np.tile(tile_m, (4, 1))
    mreo_out[:, 1024:, 1] = np.tile(tile_r, (4, 1))
    mreo_out[:, 1024:, 3] = np.tile(tile_ao, (4, 1))

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    assert int(bc_u8[..., 3].min()) == 255, f"Expected full opaque Alpha=255, got min={bc_u8[..., 3].min()}"

    Image.fromarray(bc_u8, "RGBA").save(
        OUT_DIR / "T_FF_WoodRollerBelt_BC.png", optimize=True
    )
    Image.fromarray((np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        OUT_DIR / "T_FF_WoodRollerBelt_N.png", optimize=True
    )
    Image.fromarray((np.clip(mreo_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGBA").save(
        OUT_DIR / "T_FF_WoodRollerBelt_MREO.png", optimize=True
    )
    # Also save matching full 2K Warm Oak BaseColor so trestle poles & timber accessories match belt rails
    warm_oak_full = _tint_warm_oak(wood_bc, brightness=1.08)
    Image.fromarray((np.clip(warm_oak_full, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        OUT_DIR / "T_FF_WarmOak_BC.png", optimize=True
    )

    print(f"[OK] Generated 2048x2048 Wooden Roller Belt PBR atlas -> {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
