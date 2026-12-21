#!/usr/bin/env python3
"""
Generate Tier 2 seamlessly tiling 2048x2048 PBR texture sets:
  1. assets/textures/custom/dressed_stone_foundation/T_FF_DressedStoneFoundation_{BaseColor,NormalDX,ORM}.png
     Precision-cut warm limestone ashlar pavers (clean mineral grain per-block shifted + chiseled joints).
  2. assets/textures/custom/dressed_stone_wall/T_FF_DressedStoneWall_{BaseColor,NormalDX,ORM}.png
     Coursed medieval fortress ashlar wall masonry (clean stone blocks + lime mortar + iron cramps).
  3. assets/textures/custom/golden_straw/T_FF_GoldenStraw_{BaseColor,NormalDX,ORM}.png
     Organic layered golden hay/straw fibers for the Haystack Landing Cushion.
  4. assets/textures/custom/dark_basalt/T_FF_DarkBasalt_{BaseColor,NormalDX,ORM}.png
     Deep cleaved volcanic basalt & anthracite slate (moss-free) for coal, charcoal, and Spire Phase 2.

Run:
  .venv/bin/python tools/models/generate_t2_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
UE_READY = REPO_ROOT / "assets" / "textures" / "ue_ready"
IRON_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron"
OUT_BASE = REPO_ROOT / "assets" / "textures" / "custom"

SIZE = 2048


def _load_rgb(path: Path, size: int = SIZE) -> np.ndarray:
    im = Image.open(path).convert("RGB").resize((size, size), Image.Resampling.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


def _save_rgb(arr: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    u8 = (np.clip(arr, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    Image.fromarray(u8, "RGB").save(path, optimize=True)


def _edge_diff(arr: np.ndarray) -> tuple[float, float]:
    return (
        float(np.mean(np.abs(arr[0] - arr[-1]))),
        float(np.mean(np.abs(arr[:, 0] - arr[:, -1]))),
    )


def _periodic_fbm(size: int, seed: int, octaves: list[tuple[int, float]]) -> np.ndarray:
    rng = np.random.default_rng(seed)
    total = np.zeros((size, size), dtype=np.float32)
    amp_sum = 0.0
    yy = np.fft.fftfreq(size)[:, None] * size
    xx = np.fft.fftfreq(size)[None, :] * size
    r2 = xx * xx + yy * yy
    for cutoff, weight in octaves:
        white = rng.standard_normal((size, size))
        spec = np.fft.fft2(white)
        filt = np.exp(-r2 / (2.0 * float(cutoff) ** 2))
        band = np.fft.ifft2(spec * filt).real.astype(np.float32)
        band -= band.mean()
        std = float(band.std()) + 1e-8
        total += (band / std) * float(weight)
        amp_sum += float(weight)
    total /= max(amp_sum, 1e-6)
    return np.clip(0.5 + 0.19 * total, 0.0, 1.0)


def _blend_normals_dx(base_n: np.ndarray, detail_n: np.ndarray, weight: float = 0.75) -> np.ndarray:
    b = base_n * 2.0 - 1.0
    d = detail_n * 2.0 - 1.0
    nx = b[..., 0] + d[..., 0] * weight
    ny = b[..., 1] + d[..., 1] * weight
    nz = np.maximum(b[..., 2], 0.20)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def _height_to_normal_dx(height: np.ndarray, strength: float) -> np.ndarray:
    dh_dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dh_dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx = -dh_dx * strength
    ny = -dh_dy * strength
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def _stamp_rivet(
    bc: np.ndarray,
    ndx: np.ndarray,
    orm: np.ndarray,
    iron_bc: np.ndarray,
    iron_n: np.ndarray,
    iron_orm: np.ndarray,
    cx: float,
    cy: float,
    radius: float,
) -> None:
    y0, y1 = int(np.floor(cy - radius * 2.2)), int(np.ceil(cy + radius * 2.2)) + 1
    x0, x1 = int(np.floor(cx - radius * 2.2)), int(np.ceil(cx + radius * 2.2)) + 1
    ys = (np.arange(y0, y1) % SIZE)[:, None]
    xs = (np.arange(x0, x1) % SIZE)[None, :]
    dy = ((ys.astype(np.float32) - cy + SIZE * 0.5) % SIZE) - SIZE * 0.5
    dx = ((xs.astype(np.float32) - cx + SIZE * 0.5) % SIZE) - SIZE * 0.5
    ndx_r, ndy_r = np.broadcast_arrays(dx / radius, dy / radius)
    r2 = ndx_r * ndx_r + ndy_r * ndy_r

    halo = (r2 >= 0.92) & (r2 < 1.95)
    if np.any(halo):
        hf = np.clip(1.0 - (np.sqrt(r2[halo]) - 0.96) / 0.44, 0.0, 1.0)
        hy, hx = np.broadcast_to(ys, r2.shape)[halo], np.broadcast_to(xs, r2.shape)[halo]
        bc[hy, hx] *= (1.0 - 0.34 * hf)[:, None]
        orm[hy, hx, 0] *= 1.0 - 0.38 * hf

    rmask = r2 < 1.0
    if np.any(rmask):
        hy, hx = np.broadcast_to(ys, r2.shape)[rmask], np.broadcast_to(xs, r2.shape)[rmask]
        ldx, ldy = ndx_r[rmask], ndy_r[rmask]
        nz_d = np.sqrt(np.maximum(0.0, 1.0 - r2[rmask]))
        crown = 1.25 - 0.38 * r2[rmask]
        bc[hy, hx] = np.clip(iron_bc[hy, hx] * crown[:, None], 0.04, 0.42)
        in_x = iron_n[hy, hx, 0] * 2.0 - 1.0
        in_y = iron_n[hy, hx, 1] * 2.0 - 1.0
        ndx[hy, hx, 0] = np.clip(0.5 + 0.44 * ldx + 0.10 * in_x, 0.0, 1.0)
        ndx[hy, hx, 1] = np.clip(0.5 + 0.44 * ldy + 0.10 * in_y, 0.0, 1.0)
        ndx[hy, hx, 2] = np.clip(0.5 + 0.50 * nz_d, 0.0, 1.0)
        orm[hy, hx, 0] = np.clip(iron_orm[hy, hx, 0] * 0.85, 0.55, 0.95)
        orm[hy, hx, 1] = np.clip(iron_orm[hy, hx, 1] * 0.85, 0.28, 0.55)
        orm[hy, hx, 2] = 0.88


def _build_ashlar_grid(
    n_rows: int,
    n_cols: int,
    stagger_frac: float,
    mortar_hw: float,
    bevel_w: float,
    seed: int,
    tone_range: tuple[float, float] = (0.84, 1.15),
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return (block_tone, block_shift_y, block_shift_x, mortar_mask, bevel_normal_dx) modulo SIZE."""
    rng = np.random.default_rng(seed)
    row_h = SIZE / float(n_rows)
    col_w = SIZE / float(n_cols)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)

    row_idx = np.floor(yy / row_h).astype(np.int32) % n_rows
    y_in_row = (yy % row_h) - row_h * 0.5
    dy_edge = row_h * 0.5 - np.abs(y_in_row)

    x_offset = np.where((row_idx % 2) == 1, stagger_frac * col_w, 0.0)
    xx_stagger = (xx + x_offset) % SIZE
    col_idx = np.floor(xx_stagger / col_w).astype(np.int32) % n_cols
    x_in_col = (xx_stagger % col_w) - col_w * 0.5
    dx_edge = col_w * 0.5 - np.abs(x_in_col)

    tone_table = rng.uniform(tone_range[0], tone_range[1], size=(n_rows, n_cols)).astype(np.float32)
    warm_table = rng.uniform(-0.025, 0.025, size=(n_rows, n_cols)).astype(np.float32)
    block_tone = np.stack(
        [
            tone_table[row_idx, col_idx] + warm_table[row_idx, col_idx],
            tone_table[row_idx, col_idx],
            tone_table[row_idx, col_idx] - warm_table[row_idx, col_idx],
        ],
        axis=-1,
    )
    sy_table = rng.integers(0, SIZE, size=(n_rows, n_cols), dtype=np.int32)
    sx_table = rng.integers(0, SIZE, size=(n_rows, n_cols), dtype=np.int32)
    shift_y = sy_table[row_idx, col_idx]
    shift_x = sx_table[row_idx, col_idx]

    # Strictly periodic wobble modulo SIZE, attenuated smoothly to 0 right at outer tile borders (x=0/SIZE, y=0/SIZE)
    # so stacked walls (1m/2m/4m/8m) and side-by-side or 180-deg flipped walls have 0.0000 seam discontinuity.
    outer_y = np.minimum(yy, (SIZE - 1) - yy)
    outer_x = np.minimum(xx, (SIZE - 1) - xx)
    guard_t = np.clip((np.minimum(outer_x, outer_y) - 4.0) / 22.0, 0.0, 1.0)
    guard = guard_t * guard_t * (3.0 - 2.0 * guard_t)
    px = 2.0 * np.pi * xx / float(SIZE)
    py = 2.0 * np.pi * yy / float(SIZE)
    wobble = (2.0 * np.sin(8.0 * px + 6.0 * py) + 1.2 * np.cos(16.0 * py - 4.0 * px)) * guard
    dist_y = np.maximum(0.0, dy_edge + wobble * 0.45)
    dist_x = np.maximum(0.0, dx_edge + wobble * 0.45)
    edge_dist = np.minimum(dist_x, dist_y)

    t_m = np.clip((edge_dist - mortar_hw * 0.52) / bevel_w, 0.0, 1.0)
    height = t_m * t_m * (3.0 - 2.0 * t_m)
    bevel_n = _height_to_normal_dx(height, strength=13.0)

    mortar = 1.0 - np.clip((edge_dist - mortar_hw * 0.40) / (mortar_hw * 0.55), 0.0, 1.0)
    mortar_smooth = 0.5 - 0.5 * np.cos(np.pi * mortar)
    return block_tone, shift_y, shift_x, mortar_smooth, bevel_n


def _sample_clean_stone_for_ashlar(seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Synthesize seam-free chiseled stone grain from Marble012 + clay_plaster + FBM tooling relief."""
    m_bc = _load_rgb(UE_READY / "Marble012" / "T_Marble012_BaseColor.png")
    m_n = _load_rgb(UE_READY / "Marble012" / "T_Marble012_NormalDX.png")
    m_orm = _load_rgb(UE_READY / "Marble012" / "T_Marble012_ORM.png")

    plaster_bc = _load_rgb(UE_READY / "clay_plaster" / "T_clay_plaster_BaseColor.png")
    plaster_n = _load_rgb(UE_READY / "clay_plaster" / "T_clay_plaster_NormalDX.png")
    plaster_orm = _load_rgb(UE_READY / "clay_plaster" / "T_clay_plaster_ORM.png")

    grain_h = _periodic_fbm(SIZE, seed=seed, octaves=[(12, 0.40), (36, 0.35), (110, 0.25)])
    pores_h = _periodic_fbm(SIZE, seed=seed + 7, octaves=[(64, 0.5), (180, 0.5)])
    # Subtle diagonal hand-chisel tooling striations periodic modulo 2048
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) * (2.0 * np.pi / float(SIZE))
    chisel_wave = np.sin(xx * 24.0 + yy * 6.0) * 0.35 + np.sin(xx * 48.0 - yy * 8.0) * 0.20
    relief_h = np.clip(grain_h * 0.58 + pores_h * 0.30 + (chisel_wave * 0.5 + 0.5) * 0.12, 0.0, 1.0)

    # Neutralize cool violet marble tint toward warm grey-buff cut limestone
    m_luma = m_bc[..., 0] * 0.299 + m_bc[..., 1] * 0.587 + m_bc[..., 2] * 0.114
    limestone_bc = np.stack([m_luma * 1.03, m_luma * 0.99, m_luma * 0.92], axis=-1)
    stone_bc = np.clip(limestone_bc * 0.52 + plaster_bc * 0.24 + (relief_h[:, :, None] - 0.5) * 0.14 + 0.06, 0.12, 0.68)

    chisel_n = _height_to_normal_dx(relief_h, strength=4.2)
    stone_n = _blend_normals_dx(_blend_normals_dx(m_n, plaster_n, 0.42), chisel_n, 0.55)
    stone_orm = np.stack(
        [
            np.clip(m_orm[..., 0] * 0.5 + 0.5 * (0.65 + 0.35 * relief_h), 0.45, 1.0),
            np.clip(plaster_orm[..., 1] * 0.55 + m_orm[..., 1] * 0.35 + 0.08, 0.52, 0.92),
            np.zeros((SIZE, SIZE), dtype=np.float32),
        ],
        axis=-1,
    )
    return stone_bc, stone_n, stone_orm


def _build_basketweave_ashlar_grid(
    n_bays: int,
    mortar_hw: float,
    bevel_w: float,
    seed: int,
    tone_range: tuple[float, float] = (0.91, 1.09),
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Build a 4-way (0/90/180/270) rotationally seamless basketweave dressed ashlar grid.

    Each 2m x 2m bay (512 px for n_bays=4) is split into two 2m x 1m dressed blocks,
    alternating horizontal and vertical orientations across bays so every perimeter edge
    is a continuous clean mortar seam matching all 4 rotations.
    """
    rng = np.random.default_rng(seed)
    bay_s = SIZE / float(n_bays)
    half_s = bay_s * 0.5
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)

    bay_r = np.floor(yy / bay_s).astype(np.int32) % n_bays
    bay_c = np.floor(xx / bay_s).astype(np.int32) % n_bays
    y_in_bay = yy - bay_r * bay_s
    x_in_bay = xx - bay_c * bay_s

    is_horiz = ((bay_r + bay_c) % 2) == 0
    sub_idx = np.where(
        is_horiz,
        (y_in_bay >= half_s).astype(np.int32),
        (x_in_bay >= half_s).astype(np.int32),
    )

    # Distance to enclosing block edges (before wobble)
    dy_bay = np.minimum(y_in_bay, bay_s - y_in_bay)
    dx_bay = np.minimum(x_in_bay, bay_s - x_in_bay)
    dy_split = np.abs(y_in_bay - half_s)
    dx_split = np.abs(x_in_bay - half_s)
    dist_y_raw = np.where(is_horiz, np.minimum(dy_bay, dy_split), dy_bay)
    dist_x_raw = np.where(is_horiz, dx_bay, np.minimum(dx_bay, dx_split))

    # D4-symmetric perimeter guard so outer tile borders (x=0/SIZE, y=0/SIZE) stay identically smooth across all 4 rotations
    outer_dist = np.minimum(
        np.minimum(xx, (SIZE - 1) - xx),
        np.minimum(yy, (SIZE - 1) - yy),
    )
    interior_t = np.clip((outer_dist - 4.0) / 22.0, 0.0, 1.0)
    interior_wobble = interior_t * interior_t * (3.0 - 2.0 * interior_t)

    px = 2.0 * np.pi * xx / float(SIZE)
    py = 2.0 * np.pi * yy / float(SIZE)
    # Multi-scale chisel wobble (FBM) with zero periodic sine-pinching along joints
    chisel_n_x = _periodic_fbm(SIZE, seed=seed + 13, octaves=[(18, 0.5), (54, 0.5)])
    chisel_n_y = _periodic_fbm(SIZE, seed=seed + 29, octaves=[(18, 0.5), (54, 0.5)])
    wobble_x = ((chisel_n_x - 0.5) * 4.5 + 0.6 * np.cos(12.0 * py + 0.4)) * interior_wobble
    wobble_y = ((chisel_n_y - 0.5) * 4.5 + 0.6 * np.cos(12.0 * px + 0.4)) * interior_wobble

    dist_x = np.maximum(0.0, dist_x_raw + wobble_x)
    dist_y = np.maximum(0.0, dist_y_raw + wobble_y)
    edge_dist = np.minimum(dist_x, dist_y)

    # Height profile -> crisp mortar trough (0 on outer edge) + chiseled bevel (up to 1.0 on face)
    t_m = np.clip((edge_dist - mortar_hw * 0.55) / bevel_w, 0.0, 1.0)
    height = t_m * t_m * (3.0 - 2.0 * t_m)
    bevel_n = _height_to_normal_dx(height, strength=13.0)

    mortar = 1.0 - np.clip((edge_dist - mortar_hw * 0.42) / (mortar_hw * 0.52), 0.0, 1.0)
    mortar = 0.5 - 0.5 * np.cos(np.pi * mortar)

    tone_table = rng.uniform(tone_range[0], tone_range[1], size=(n_bays, n_bays, 2)).astype(np.float32)
    warm_table = rng.uniform(-0.025, 0.025, size=(n_bays, n_bays, 2)).astype(np.float32)
    t_val = tone_table[bay_r, bay_c, sub_idx]
    w_val = warm_table[bay_r, bay_c, sub_idx]
    block_tone = np.stack([t_val + w_val, t_val, t_val - w_val], axis=-1)

    sy_table = rng.integers(0, SIZE, size=(n_bays, n_bays, 2), dtype=np.int32)
    sx_table = rng.integers(0, SIZE, size=(n_bays, n_bays, 2), dtype=np.int32)
    shift_y = sy_table[bay_r, bay_c, sub_idx]
    shift_x = sx_table[bay_r, bay_c, sub_idx]
    return block_tone, shift_y, shift_x, mortar, bevel_n, height


def generate_dressed_stone_foundation() -> None:
    out_dir = OUT_BASE / "dressed_stone_foundation"
    base_bc, base_n, base_orm = _sample_clean_stone_for_ashlar(seed=310)
    block_tone, sy, sx, mortar, bevel_n, block_h = _build_basketweave_ashlar_grid(
        n_bays=4, mortar_hw=7.2, bevel_w=15.0, seed=412, tone_range=(0.91, 1.08)
    )
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    iy = (yy + sy) % SIZE
    ix = (xx + sx) % SIZE

    stone_bc = np.clip(base_bc[iy, ix] * block_tone * 0.96, 0.12, 0.70)
    mortar_col = np.array([0.145, 0.138, 0.126], dtype=np.float32)
    bc_out = stone_bc * (1.0 - mortar[:, :, None]) + mortar_col[None, None, :] * mortar[:, :, None]

    # Attenuate micro-grain normal inside deep mortar seam so all 4 perimeter edges match cleanly
    micro_w = np.clip(block_h * 1.15, 0.0, 1.0)[:, :, None]
    flat_n = np.array([0.5, 0.5, 1.0], dtype=np.float32)[None, None, :]
    grain_n = flat_n * (1.0 - micro_w) + base_n[iy, ix] * micro_w
    n_out = _blend_normals_dx(grain_n, bevel_n, 0.92)

    orm_blk = base_orm[iy, ix]
    ao_face = np.clip(orm_blk[..., 0] * (0.48 + 0.52 * block_h), 0.24, 1.0)
    ao = ao_face * (1.0 - mortar) + 0.26 * mortar
    rough_face = np.clip(orm_blk[..., 1], 0.50, 0.92)
    rough = np.clip(rough_face * (1.0 - mortar) + 0.90 * mortar, 0.50, 0.96)
    orm_out = np.stack([ao, rough, np.zeros((SIZE, SIZE), dtype=np.float32)], axis=-1)

    _save_rgb(bc_out, out_dir / "T_FF_DressedStoneFoundation_BaseColor.png")
    _save_rgb(n_out, out_dir / "T_FF_DressedStoneFoundation_NormalDX.png")
    _save_rgb(orm_out, out_dir / "T_FF_DressedStoneFoundation_ORM.png")
    rd, cd = _edge_diff(bc_out)
    print(f"[OK] DressedStoneFoundation (wrap row={rd:.4f}, col={cd:.4f}) -> {out_dir}")


def generate_dressed_stone_wall() -> None:
    out_dir = OUT_BASE / "dressed_stone_wall"
    base_bc, base_n, base_orm = _sample_clean_stone_for_ashlar(seed=520)

    # Exact 8 horizontal courses x 4 columns running-bond dressed limestone ashlar:
    # - Horizontal mortar joints align strictly on y = 0 / SIZE (0.0000 stacking seam across 1m/2m/4m/8m walls)
    # - Even rows have mortar joints at x = 0 / SIZE; odd rows straddle x = 0 symmetrically so side-by-side
    #   and 180-deg flipped walls align cleanly with zero cut stones.
    block_tone, sy, sx, mortar, bevel_n = _build_ashlar_grid(
        n_rows=8, n_cols=4, stagger_frac=0.5, mortar_hw=7.8, bevel_w=14.0, seed=618, tone_range=(0.89, 1.09)
    )
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    iy = (yy + sy) % SIZE
    ix = (xx + sx) % SIZE

    stone_bc = np.clip(base_bc[iy, ix] * block_tone * 0.94, 0.11, 0.68)
    # Subtle periodic rain-wash darkening along the top edge of horizontal stone courses
    course_y = (yy.astype(np.float32) % (SIZE / 8.0)) / (SIZE / 8.0)
    runoff = (0.65 + 0.35 * np.sin(2.0 * np.pi * xx.astype(np.float32) / 256.0 + 0.7)) * np.clip(1.0 - course_y / 0.22, 0.0, 1.0)
    stone_bc *= (1.0 - 0.11 * runoff)[:, :, None]

    mortar_col = np.array([0.155, 0.148, 0.135], dtype=np.float32)
    bc_out = stone_bc * (1.0 - mortar[:, :, None]) + mortar_col[None, None, :] * mortar[:, :, None]

    # Attenuate micro-grain normal inside deep mortar seam so stacked/adjacent edges match cleanly
    micro_w = np.clip(1.0 - mortar * 1.15, 0.0, 1.0)[:, :, None]
    flat_n = np.array([0.5, 0.5, 1.0], dtype=np.float32)[None, None, :]
    grain_n = flat_n * (1.0 - micro_w) + base_n[iy, ix] * micro_w
    n_out = _blend_normals_dx(grain_n, bevel_n, 0.90)

    orm_blk = base_orm[iy, ix]
    ao_face = np.clip(orm_blk[..., 0] * (1.0 - 0.52 * mortar), 0.24, 1.0)
    ao = ao_face * (1.0 - mortar) + 0.26 * mortar
    rough_face = np.clip(orm_blk[..., 1], 0.52, 0.92)
    rough = np.clip(rough_face * (1.0 - mortar) + 0.90 * mortar, 0.52, 0.96)
    orm_out = np.stack([ao, rough, np.zeros((SIZE, SIZE), dtype=np.float32)], axis=-1)

    _save_rgb(bc_out, out_dir / "T_FF_DressedStoneWall_BaseColor.png")
    _save_rgb(n_out, out_dir / "T_FF_DressedStoneWall_NormalDX.png")
    _save_rgb(orm_out, out_dir / "T_FF_DressedStoneWall_ORM.png")
    rd, cd = _edge_diff(bc_out)
    print(f"[OK] DressedStoneWall (wrap row={rd:.4f}, col={cd:.4f}) -> {out_dir}")


def generate_dark_basalt() -> None:
    """Deep cleaved dark basalt & anthracite slate (moss-free, stripe-free) for Coal, Charcoal, and Spire Phase 2."""
    out_dir = OUT_BASE / "dark_basalt"
    plaster_bc = _load_rgb(UE_READY / "clay_plaster" / "T_clay_plaster_BaseColor.png")
    plaster_n = _load_rgb(UE_READY / "clay_plaster" / "T_clay_plaster_NormalDX.png")
    plaster_orm = _load_rgb(UE_READY / "clay_plaster" / "T_clay_plaster_ORM.png")

    macro_f = _periodic_fbm(SIZE, seed=902, octaves=[(6, 0.45), (18, 0.35), (48, 0.20)])
    micro_f = _periodic_fbm(SIZE, seed=919, octaves=[(64, 0.55), (180, 0.45)])
    # Natural conchoidal fracture ridges via domain-warped FBM difference (zero sine striping)
    ridge = np.abs(macro_f - 0.5) * 2.0
    h_field = np.clip((1.0 - ridge) * 0.52 + micro_f * 0.48, 0.0, 1.0)

    p_luma = plaster_bc[..., 0] * 0.299 + plaster_bc[..., 1] * 0.587 + plaster_bc[..., 2] * 0.114
    # Deep volcanic charcoal-basalt in sRGB space (#16181D .. #2E323C)
    basalt_val = np.clip(0.085 + p_luma * 0.045 + (h_field - 0.5) * 0.055, 0.065, 0.165)
    bc_out = np.stack([basalt_val * 0.94, basalt_val * 0.97, basalt_val * 1.05], axis=-1)

    n_fracture = _height_to_normal_dx(h_field, strength=4.2)
    n_out = _blend_normals_dx(plaster_n, n_fracture, 0.68)
    ao = np.clip(plaster_orm[..., 0] * (0.58 + 0.42 * h_field), 0.32, 1.0)
    rough = np.clip(0.66 + (0.5 - micro_f) * 0.24 + (1.0 - h_field) * 0.10, 0.56, 0.92)
    orm_out = np.stack([ao, rough, np.zeros((SIZE, SIZE), dtype=np.float32)], axis=-1)

    _save_rgb(bc_out, out_dir / "T_FF_DarkBasalt_BaseColor.png")
    _save_rgb(n_out, out_dir / "T_FF_DarkBasalt_NormalDX.png")
    _save_rgb(orm_out, out_dir / "T_FF_DarkBasalt_ORM.png")
    rd, cd = _edge_diff(bc_out)
    print(f"[OK] DarkBasalt (wrap row={rd:.4f}, col={cd:.4f}) -> {out_dir}")


def generate_golden_straw() -> None:
    """Organic layered golden straw fibers rendered by stamping hundreds of wrapped curved straw stalks."""
    out_dir = OUT_BASE / "golden_straw"
    rng = np.random.default_rng(777)

    # Warm golden-ochre shadowed straw bed so dense stalks blend seamlessly
    macro = _periodic_fbm(SIZE, seed=811, octaves=[(6, 0.50), (20, 0.35), (64, 0.15)])
    straw_h = (macro * 0.36).astype(np.float32)
    straw_col = np.broadcast_to(np.array([0.42, 0.31, 0.10], dtype=np.float32), (SIZE, SIZE, 3)).copy()

    # Stamp 4,200 finite-length organic straw stalks wrapping cleanly modulo 2048px
    n_stalks = 4200
    angles = rng.normal(0.18, 0.52, size=n_stalks)  # mostly horizontal swirl with organic spread
    lengths = rng.uniform(160.0, 380.0, size=n_stalks)
    widths = rng.uniform(5.5, 11.0, size=n_stalks)
    cxs = rng.uniform(0.0, SIZE, size=n_stalks)
    cys = rng.uniform(0.0, SIZE, size=n_stalks)
    tones = rng.uniform(0.76, 1.24, size=n_stalks)
    warmths = rng.uniform(-0.04, 0.04, size=n_stalks)

    for k in range(n_stalks):
        ang = float(angles[k])
        half_l = float(lengths[k]) * 0.5
        hw = float(widths[k]) * 0.5
        pad = int(math.ceil(max(abs(half_l * math.cos(ang)), abs(half_l * math.sin(ang))) + hw * 2.0 + 4))
        cx, cy = float(cxs[k]), float(cys[k])
        x0 = int(math.floor(cx)) - pad
        x1 = int(math.ceil(cx)) + pad + 1
        y0 = int(math.floor(cy)) - pad
        y1 = int(math.ceil(cy)) + pad + 1

        xs_loc = np.arange(x0, x1, dtype=np.float32) - cx
        ys_loc = np.arange(y0, y1, dtype=np.float32) - cy
        ca, sa = math.cos(ang), math.sin(ang)
        u = xs_loc[None, :] * ca + ys_loc[:, None] * sa
        v = -xs_loc[None, :] * sa + ys_loc[:, None] * ca
        # Slight natural stalk bend
        bend = v - (u / half_l) ** 2 * (hw * 0.9)
        stalk_prof = np.clip(1.0 - (bend / hw) ** 2, 0.0, 1.0) * np.clip(1.0 - (np.abs(u) / half_l) ** 4, 0.0, 1.0)
        mask = stalk_prof > 0.08
        if not np.any(mask):
            continue

        iy = (np.arange(y0, y1) % SIZE)[:, None]
        ix = (np.arange(x0, x1) % SIZE)[None, :]
        my, mx = np.broadcast_to(iy, mask.shape)[mask], np.broadcast_to(ix, mask.shape)[mask]
        h_val = (0.38 + 0.62 * stalk_prof[mask]).astype(np.float32)
        higher = h_val > straw_h[my, mx]
        if not np.any(higher):
            continue
        my_h, mx_h = my[higher], mx[higher]
        hv = h_val[higher]
        straw_h[my_h, mx_h] = hv
        t = float(tones[k])
        wm = float(warmths[k])
        base_r = np.clip((0.68 + 0.14 * hv) * t + wm, 0.08, 0.92)
        base_g = np.clip((0.52 + 0.13 * hv) * t, 0.06, 0.80)
        base_b = np.clip((0.18 + 0.07 * hv) * t - wm, 0.02, 0.44)
        straw_col[my_h, mx_h, 0] = base_r
        straw_col[my_h, mx_h, 1] = base_g
        straw_col[my_h, mx_h, 2] = base_b

    bc_out = np.clip(straw_col * (0.86 + 0.28 * macro[:, :, None]), 0.04, 0.92)
    n_out = _height_to_normal_dx(straw_h, strength=5.8)
    ao = np.clip(0.30 + 0.70 * straw_h, 0.25, 1.0)
    rough = np.clip(0.92 - 0.16 * straw_h + (macro - 0.5) * 0.08, 0.68, 0.96)
    orm_out = np.stack([ao, rough, np.zeros((SIZE, SIZE), dtype=np.float32)], axis=-1)

    _save_rgb(bc_out, out_dir / "T_FF_GoldenStraw_BaseColor.png")
    _save_rgb(n_out, out_dir / "T_FF_GoldenStraw_NormalDX.png")
    _save_rgb(orm_out, out_dir / "T_FF_GoldenStraw_ORM.png")
    rd, cd = _edge_diff(bc_out)
    print(f"[OK] GoldenStraw (wrap row={rd:.4f}, col={cd:.4f}) -> {out_dir}")


def main() -> int:
    import math as _m  # ensure math in module scope
    globals()["math"] = _m
    generate_dressed_stone_foundation()
    generate_dressed_stone_wall()
    generate_dark_basalt()
    generate_golden_straw()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
