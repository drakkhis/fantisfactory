#!/usr/bin/env python3
"""
Deterministic 2048x2048 seamless tileable DirectX PBR generator for FantisFactory Keep / HUB:
  1. T_FF_LimePlaster_{BaseColor,NormalDX,ORM}  -> M_FF_LimePlaster
  2. T_FF_SlateShingles_{BaseColor,NormalDX,ORM} -> M_FF_SlateShingles

All heightfields are strictly periodic across [0, N) so wrapping/tiling is 100% seamless.
NormalDX uses Unreal Engine DirectX convention: +X = Red right, +Y = Green DOWN, +Z = Blue out.
ORM packs: R = Ambient Occlusion, G = Roughness, B = Metallic.

Run:
  .venv/bin/python tools/models/generate_hub_arch_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "hub_arch"
SIZE = 2048


def _periodic_fbm(size: int, octaves: list[tuple[int, float]], seed: int) -> np.ndarray:
    """Fast strictly-periodic value noise FBM in [0, 1] using FFT/bilinear upsampled grids."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    w_sum = 0.0
    for freq, amp in octaves:
        grid = rng.random((freq, freq), dtype=np.float32)
        # Tile 3x3 before cubic/bilinear resize so edges wrap periodically with zero seam
        tiled = np.tile(grid, (3, 3))
        im = Image.fromarray((tiled * 255.0).astype(np.float32), mode="F").resize(
            (size * 3 // 1 if False else size * 3, size * 3), resample=Image.Resampling.BICUBIC
        )
        arr = np.asarray(im, dtype=np.float32)[size : 2 * size, size : 2 * size] / 255.0
        acc += arr * amp
        w_sum += amp
    acc /= max(w_sum, 1e-6)
    return np.clip(acc, 0.0, 1.0)


def _height_to_normal_dx(height: np.ndarray, strength: float = 3.0) -> np.ndarray:
    """
    Convert periodic scalar height [0..1] into UE5 DirectX tangent-space normal map [0..1].
      - dH/du (right = +X): slope + => normal tilts -X => R < 0.5
      - dH/dv (down  = +Y row index in image): in DX tangent space +Y is DOWN,
        so higher height downward means surface slopes upward => normal tilts -Y (up) => G < 0.5!
    Let's verify both signs on an embossed horizontal shingle ledge whose height drops going DOWN
    (ridge step DOWN as row index increases -> dH/drow < 0 -> normal should tilt DOWN (+Y) -> G > 0.5!):
      Wait: row index v increases downward (+Y in image UV = downward!).
      If height drops going down (top higher than bottom, like a roof shingle course overhang),
      the bottom bevel face normals point DOWN (+Y_img), which in DX (+Y_down) means ny > 0 (G > 0.5)!
      With dy = height[row+1] - height[row-1] < 0, -dy * strength > 0 => ny = clip(0.5 - 0.5 * (-dy)... wait):
      Standard Sobel/central diff:
        dh_dx = (roll(-1, axis=1) - roll(+1, axis=1)) * 0.5 * strength  (right - left)
        dh_dy = (roll(-1, axis=0) - roll(+1, axis=0)) * 0.5 * strength  (down  - up)
      Wait: surface z(x,y) = H(x,y). In right-handed coords where x=right, y_up=-y_img, z=out:
        Normal = normalize(-dH/dx, -dH/d(y_up), 1) = normalize(-dh_dx, +dh_dy, 1) in GL (+Y up)!
        In DX (+Y down): flip G channel => ny_dx = -ny_gl = -dh_dy!
        Check test case: shingle ledge overlapping downward: row_up has H=1.0, row_down has H=0.2 =>
          dh_dy = 0.2 - 1.0 = -0.8 => ny_dx = -(-0.8) = +0.8 (G > 0.5)! That matches DirectX Green-Down!
    """
    dh_dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * (0.5 * strength)
    dh_dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * (0.5 * strength)
    nx = -dh_dx
    ny = -dh_dy
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    return np.stack([0.5 + 0.5 * nx, 0.5 + 0.5 * ny, 0.5 + 0.5 * nz], axis=-1)


def _save_pbr(prefix: str, bc: np.ndarray, ndx: np.ndarray, ao: np.ndarray, rough: np.ndarray, metal: np.ndarray) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bc_u8 = np.clip(np.round(bc * 255.0), 0, 255).astype(np.uint8)
    ndx_u8 = np.clip(np.round(ndx * 255.0), 0, 255).astype(np.uint8)
    orm_u8 = np.stack([
        np.clip(np.round(ao * 255.0), 0, 255).astype(np.uint8),
        np.clip(np.round(rough * 255.0), 0, 255).astype(np.uint8),
        np.clip(np.round(metal * 255.0), 0, 255).astype(np.uint8),
    ], axis=-1)
    Image.fromarray(bc_u8, mode="RGB").save(OUT_DIR / f"{prefix}_BaseColor.png")
    Image.fromarray(ndx_u8, mode="RGB").save(OUT_DIR / f"{prefix}_NormalDX.png")
    Image.fromarray(orm_u8, mode="RGB").save(OUT_DIR / f"{prefix}_ORM.png")
    print(f"[OK] Generated 2K PBR set {prefix} -> {OUT_DIR}", flush=True)


def generate_lime_plaster() -> None:
    """Warm aged medieval lime-wash plaster with subtle trowel sweeps & mineral grit."""
    rng = np.random.default_rng(101)
    broad = _periodic_fbm(SIZE, [(4, 0.55), (8, 0.30), (16, 0.15)], seed=11)
    trowel = _periodic_fbm(SIZE, [(12, 0.45), (24, 0.35), (48, 0.20)], seed=17)
    grit = _periodic_fbm(SIZE, [(96, 0.45), (192, 0.35), (384, 0.20)], seed=23)
    fine = rng.normal(0.0, 0.018, (SIZE, SIZE)).astype(np.float32)

    # Warm cream/parchment plaster palette with subtle aged sepia/moss weathering near patches
    base_warm = np.array([0.84, 0.78, 0.67], dtype=np.float32)[None, None, :]
    stain_tone = np.array([0.69, 0.63, 0.52], dtype=np.float32)[None, None, :]
    chalk_tone = np.array([0.90, 0.86, 0.77], dtype=np.float32)[None, None, :]

    mix_stain = np.clip((broad - 0.35) * 1.4, 0.0, 1.0)[..., None]
    mix_chalk = np.clip((trowel - 0.55) * 1.5, 0.0, 1.0)[..., None]
    bc = base_warm * (1.0 - 0.38 * mix_stain) + stain_tone * (0.38 * mix_stain)
    bc = bc * (1.0 - 0.22 * mix_chalk) + chalk_tone * (0.22 * mix_chalk)
    bc = np.clip(bc + (grit[..., None] - 0.5) * 0.055 + fine[..., None] * 0.35, 0.35, 0.94)

    height = np.clip(0.55 * trowel + 0.30 * broad + 0.15 * grit + 0.25 * fine, 0.0, 1.0)
    ndx = _height_to_normal_dx(height, strength=1.8)

    rough = np.clip(0.84 + 0.07 * (broad - 0.5) + 0.06 * (grit - 0.5), 0.76, 0.94)
    ao = np.clip(0.92 + 0.08 * broad - 0.04 * (1.0 - trowel), 0.85, 1.0)
    metal = np.zeros_like(rough)
    _save_pbr("T_FF_LimePlaster", bc, ndx, ao, rough, metal)


def generate_slate_shingles() -> None:
    """Weathered charcoal/blue-grey overlapping medieval roof slate courses."""
    rng = np.random.default_rng(202)
    n_rows = 12
    n_cols = 8
    row_h = SIZE / float(n_rows)
    col_w = SIZE / float(n_cols)

    yy = np.arange(SIZE, dtype=np.float32)[:, None]
    xx = np.arange(SIZE, dtype=np.float32)[None, :]

    coarse = _periodic_fbm(SIZE, [(16, 0.5), (32, 0.35), (64, 0.15)], seed=31)
    grain = _periodic_fbm(SIZE, [(64, 0.4), (128, 0.4), (256, 0.2)], seed=47)
    micro = _periodic_fbm(SIZE, [(256, 0.5), (512, 0.5)], seed=59)

    row_f = yy / row_h
    row_idx = (np.floor(row_f).astype(np.int32)) % n_rows
    v_in = row_f - np.floor(row_f)  # 0 at top of exposed course, 1 at bottom drip edge

    # Stagger alternate rows by half-tile width + slight deterministic width jitter per tile
    stagger = ((row_idx % 2) * 0.5) * col_w
    col_f = ((xx + stagger) % SIZE) / col_w
    col_idx = (np.floor(col_f).astype(np.int32)) % n_cols
    u_in = col_f - np.floor(col_f)

    # Deterministic per-tile attributes (wrapping across n_rows x n_cols)
    tile_tone = rng.uniform(0.0, 1.0, (n_rows, n_cols)).astype(np.float32)[row_idx, col_idx]
    tile_tilt = rng.uniform(-0.06, 0.06, (n_rows, n_cols)).astype(np.float32)[row_idx, col_idx]
    tile_blue = rng.uniform(0.0, 1.0, (n_rows, n_cols)).astype(np.float32)[row_idx, col_idx]
    tile_chip = rng.uniform(-0.025, 0.025, (n_rows, n_cols)).astype(np.float32)[row_idx, col_idx]

    # Wavy chipped bottom overlap edge so shingles look hand-split, not flat rectangles
    edge_wave = (coarse - 0.5) * 0.055 + (grain - 0.5) * 0.025 + tile_chip
    drip_pos = 0.93 + edge_wave  # bottom ~7% of each course drops sharply under next overlap

    # Vertical seam joints between adjacent tiles (~3.2% width + slight bevel)
    seam_w = 0.024 + (grain - 0.5) * 0.008
    dist_v_seam = np.minimum(u_in, 1.0 - u_in)
    v_seam_mask = np.clip((dist_v_seam - seam_w * 0.5) / 0.018, 0.0, 1.0)

    # Course overlap profile: gentle upward slope from top (0.28) to drip_pos (0.94), then steep shadow undercut
    slope_h = 0.30 + 0.62 * np.clip(v_in / np.maximum(drip_pos, 0.5), 0.0, 1.0)
    undercut = np.clip((drip_pos - v_in) / 0.045, 0.0, 1.0)
    # Also darken top 5% shadow cast from course above
    top_shadow = np.clip((v_in - 0.01) / 0.08, 0.0, 1.0)

    height = slope_h * (0.35 + 0.65 * undercut) * (0.45 + 0.55 * v_seam_mask)
    height += tile_tilt * (u_in - 0.5) + (grain - 0.5) * 0.09 + (micro - 0.5) * 0.035
    height = np.clip(height, 0.0, 1.0)
    ndx = _height_to_normal_dx(height, strength=4.2)

    # Base slate colors: cool charcoal-slate with occasional warm iron-slate & green-grey tiles
    slate_cool = np.array([0.21, 0.24, 0.28], dtype=np.float32)[None, None, :]
    slate_mid = np.array([0.27, 0.30, 0.33], dtype=np.float32)[None, None, :]
    slate_warm = np.array([0.31, 0.31, 0.29], dtype=np.float32)[None, None, :]
    moss_col = np.array([0.22, 0.28, 0.17], dtype=np.float32)[None, None, :]

    bc = slate_cool * (1.0 - tile_blue[..., None]) + slate_mid * tile_blue[..., None]
    bc = bc * (1.0 - 0.45 * tile_tone[..., None]) + slate_warm * (0.45 * tile_tone[..., None])
    bc *= (0.86 + 0.26 * grain[..., None] + 0.08 * (micro[..., None] - 0.5))

    # Subtle weathered lichen/moss in recessed joints & drips
    crevice = (1.0 - undercut) * 0.6 + (1.0 - v_seam_mask) * 0.5 + (1.0 - top_shadow) * 0.4
    moss_mask = np.clip((coarse - 0.58) * 3.0 * np.clip(crevice, 0.0, 1.0), 0.0, 0.65)[..., None]
    bc = bc * (1.0 - moss_mask) + moss_col * moss_mask

    # Crisp dark undercut shadow beneath each shingle course & in vertical gaps
    shadow_mul = (0.42 + 0.58 * top_shadow) * (0.38 + 0.62 * undercut) * (0.42 + 0.58 * v_seam_mask)
    bc = np.clip(bc * shadow_mul[..., None], 0.03, 0.62)

    ao = np.clip(0.45 + 0.55 * top_shadow * undercut * v_seam_mask, 0.38, 1.0)
    rough = np.clip(0.64 + 0.16 * (1.0 - grain) + 0.14 * moss_mask[..., 0], 0.54, 0.88)
    metal = np.zeros_like(rough)
    _save_pbr("T_FF_SlateShingles", bc, ndx, ao, rough, metal)


def main() -> int:
    generate_lime_plaster()
    generate_slate_shingles()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
