#!/usr/bin/env python3
"""
Generate cohesive custom Tier 0 PBR base-material textures + shared UE5 macro-variation mask:

  1. assets/textures/custom/wrought_iron/T_FF_WroughtIron_{BaseColor,NormalDX,ORM}.png (2048x2048)
     Replaces industrial diamond-plate (metal_plate) with blackened hand-forged wrought iron.
  2. assets/textures/custom/timber_planks/T_FF_TimberPlanks_{BaseColor,NormalDX,ORM}.png (2048x2048)
     Replaces cold desaturated grey brown_planks_03 with rich seasoned dark walnut/oak planks.
  3. assets/textures/custom/brass/T_FF_Brass_{BaseColor,NormalDX,ORM}.png (2048x2048)
     Upgrades flat pale brass (Metal048A) to warm antique brushed brass derived from Metal048B.
  4. assets/textures/custom/shared/T_FF_MacroVariation_Linear.png (512x512)
     Seamless linear 3-channel world-space anti-tiling macro cloud/wear/grime mask (zero-mean @ 0.5).

Run:
  .venv/bin/python tools/models/generate_base_material_textures.py
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
UE_READY = REPO_ROOT / "assets" / "textures" / "ue_ready"
CUSTOM_DIR = REPO_ROOT / "assets" / "textures" / "custom"

SIZE = 2048

# Exact detected interior plank column intervals inside 2048px-upscaled brown_planks_03
PLANK_SPANS_2K: list[tuple[int, int]] = [
    (14, 238),
    (264, 482),
    (508, 704),
    (728, 926),
    (952, 1134),
    (1160, 1344),
    (1372, 1574),
    (1600, 1796),
    (1822, 2036),
]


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
    """Synthesize strictly periodic [0, 1] 2D smooth multi-octave noise via FFT."""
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


def _periodic_voronoi_dimples(size: int, n_cells: int, jitter: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Return periodic squared-distance dimple bowl depth and ridge factor on a size x size grid."""
    rng = np.random.default_rng(seed)
    pts_x = (np.arange(n_cells)[:, None] + 0.5 + rng.uniform(-jitter, jitter, (n_cells, n_cells))) % n_cells
    pts_y = (np.arange(n_cells)[None, :] + 0.5 + rng.uniform(-jitter, jitter, (n_cells, n_cells))) % n_cells

    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) * (n_cells / float(size))
    cell_i = np.floor(xx).astype(np.int32) % n_cells
    cell_j = np.floor(yy).astype(np.int32) % n_cells

    min_d1 = np.full((size, size), 1e9, dtype=np.float32)
    min_d2 = np.full((size, size), 1e9, dtype=np.float32)

    for di in (-1, 0, 1):
        ni = (cell_i + di) % n_cells
        for dj in (-1, 0, 1):
            nj = (cell_j + dj) % n_cells
            px = pts_x[ni, nj]
            py = pts_y[ni, nj]
            dx = ((xx - px + n_cells * 0.5) % n_cells) - n_cells * 0.5
            dy = ((yy - py + n_cells * 0.5) % n_cells) - n_cells * 0.5
            d2 = dx * dx + dy * dy
            nearer1 = d2 < min_d1
            min_d2 = np.where(nearer1, min_d1, np.minimum(min_d2, d2))
            min_d1 = np.where(nearer1, d2, min_d1)

    d1 = np.sqrt(min_d1)
    d2 = np.sqrt(min_d2)
    # Hammer dimple bowl (0 in center, rising smoothly to ridges) + Voronoi ridge mask
    bowl = np.clip(d1 / 0.72, 0.0, 1.0) ** 1.45
    ridge = np.clip(1.0 - (d2 - d1) / 0.16, 0.0, 1.0)
    return bowl, ridge


def _height_to_normal_dx(height: np.ndarray, strength: float) -> np.ndarray:
    """Convert a periodic heightfield (rows=down, cols=right) to DirectX NormalDX [0..1]."""
    dh_dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dh_dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx = -dh_dx * strength
    ny = -dh_dy * strength
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def _blend_normals_dx(base_n: np.ndarray, detail_n: np.ndarray, weight: float) -> np.ndarray:
    b = base_n * 2.0 - 1.0
    d = detail_n * 2.0 - 1.0
    nx = b[..., 0] + d[..., 0] * weight
    ny = b[..., 1] + d[..., 1] * weight
    nz = np.maximum(b[..., 2], 0.20)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def generate_wrought_iron() -> None:
    src_dir = UE_READY / "Metal055A"
    out_dir = CUSTOM_DIR / "wrought_iron"
    src_bc = _load_rgb(src_dir / "T_Metal055A_BaseColor.png", SIZE)
    src_n = _load_rgb(src_dir / "T_Metal055A_NormalDX.png", SIZE)
    src_orm = _load_rgb(src_dir / "T_Metal055A_ORM.png", SIZE)

    # Organic hand-forged indentations (soft spherical peen dimples + multi-scale forge patina, zero sharp cell web)
    bowl_coarse, _ = _periodic_voronoi_dimples(SIZE, n_cells=12, jitter=0.45, seed=101)
    bowl_mid, _ = _periodic_voronoi_dimples(SIZE, n_cells=22, jitter=0.45, seed=202)
    peen_coarse = 1.0 - (1.0 - np.clip(bowl_coarse, 0.0, 1.0)) ** 2
    peen_mid = 1.0 - (1.0 - np.clip(bowl_mid, 0.0, 1.0)) ** 2
    macro_noise = _periodic_fbm(SIZE, seed=303, octaves=[(4, 0.45), (10, 0.35), (24, 0.20)])
    forge_blotch = _periodic_fbm(SIZE, seed=404, octaves=[(7, 0.40), (18, 0.35), (48, 0.25)])
    micro_grain = _periodic_fbm(SIZE, seed=409, octaves=[(64, 0.5), (140, 0.5)])

    # Composite subtle hammered heightfield (organic overlapping hammer peens + fine forge texture)
    height = 0.42 * peen_coarse + 0.24 * peen_mid + 0.22 * macro_noise + 0.12 * micro_grain
    hammer_n = _height_to_normal_dx(height, strength=18.0)
    n_out = _blend_normals_dx(src_n, hammer_n, weight=0.92)

    # Darkened forge-scale charcoal iron (#34383E base, organic soot/oxide blotches & subtle brushed iron sheen)
    metal_luma = np.mean(src_bc, axis=-1)
    forge_patina = np.clip(0.55 * (1.0 - forge_blotch) + 0.25 * (1.0 - macro_noise) + 0.20 * (1.0 - peen_coarse), 0.0, 1.0)
    base_value = (0.145 + 0.085 * forge_blotch + 0.045 * macro_noise + 0.025 * peen_mid) * (
        0.84 + 0.22 * metal_luma
    )
    # Cool charcoal-steel gleam on raised work vs subtly warmer iron-oxide patina in blotches
    r_ch = base_value * (0.96 + 0.07 * forge_patina)
    g_ch = base_value * (0.98 + 0.02 * forge_patina)
    b_ch = base_value * (1.04 - 0.06 * forge_patina)
    bc_out = np.clip(np.stack([r_ch, g_ch, b_ch], axis=-1), 0.04, 0.44)

    ao = np.clip(src_orm[..., 0] * (0.80 + 0.16 * peen_coarse - 0.08 * forge_patina), 0.68, 1.0)
    roughness = np.clip(
        0.52 - 0.10 * peen_coarse + 0.18 * forge_patina + 0.10 * (src_orm[..., 1] - 0.27),
        0.34,
        0.74,
    )
    metallic = np.clip(0.95 - 0.09 * forge_patina, 0.84, 0.96)
    orm_out = np.stack([ao, roughness, metallic], axis=-1)

    _save_rgb(bc_out, out_dir / "T_FF_WroughtIron_BaseColor.png")
    _save_rgb(n_out, out_dir / "T_FF_WroughtIron_NormalDX.png")
    _save_rgb(orm_out, out_dir / "T_FF_WroughtIron_ORM.png")
    print(f"[OK] T_FF_WroughtIron -> {out_dir} mean_BC={bc_out.mean(axis=(0,1)).round(3)} edge_diff={_edge_diff(bc_out)}")


def generate_timber_planks() -> None:
    src_dir = UE_READY / "brown_planks_03"
    out_dir = CUSTOM_DIR / "timber_planks"
    raw_bc = _load_rgb(src_dir / "T_brown_planks_03_BaseColor.png", SIZE)
    raw_n = _load_rgb(src_dir / "T_brown_planks_03_NormalDX.png", SIZE)
    raw_orm = _load_rgb(src_dir / "T_brown_planks_03_ORM.png", SIZE)

    rng = np.random.default_rng(771)
    num_planks = 8
    plank_w = SIZE // num_planks  # 256px

    bc_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    n_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    orm_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)

    # Reassemble 8 equal 256px planks from distinct spans of brown_planks_03 with equalized warmth
    for p in range(num_planks):
        x0 = p * plank_w
        x1 = x0 + plank_w
        sx0, sx1 = PLANK_SPANS_2K[(p * 5 + 1) % len(PLANK_SPANS_2K)]
        patch_bc = np.asarray(
            Image.fromarray((np.clip(raw_bc[:, sx0:sx1, :], 0.0, 1.0) * 255.0).astype(np.uint8)).resize(
                (plank_w, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        patch_n = np.asarray(
            Image.fromarray((np.clip(raw_n[:, sx0:sx1, :], 0.0, 1.0) * 255.0).astype(np.uint8)).resize(
                (plank_w, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        patch_orm = np.asarray(
            Image.fromarray((np.clip(raw_orm[:, sx0:sx1, :], 0.0, 1.0) * 255.0).astype(np.uint8)).resize(
                (plank_w, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0

        y_shift = int(rng.integers(0, SIZE))
        patch_bc = np.roll(patch_bc, y_shift, axis=0)
        patch_n = np.roll(patch_n, y_shift, axis=0)
        patch_orm = np.roll(patch_orm, y_shift, axis=0)
        if p % 2 == 1:
            patch_bc = patch_bc[:, ::-1, :]
            patch_n = patch_n[:, ::-1, :].copy()
            patch_n[..., 0] = 1.0 - patch_n[..., 0]
            patch_orm = patch_orm[:, ::-1, :]

        # Normalize per-plank brightness around 0.34 before grading to rich seasoned walnut (~#5C402B)
        p_mean = float(patch_bc.mean())
        norm_mul = 0.34 / max(p_mean, 0.15)
        tone = float(rng.uniform(0.92, 1.08))
        warm_shift = float(rng.uniform(0.95, 1.05))
        graded = np.empty_like(patch_bc)
        graded[..., 0] = patch_bc[..., 0] * norm_mul * 1.08 * tone * warm_shift
        graded[..., 1] = patch_bc[..., 1] * norm_mul * 0.77 * tone
        graded[..., 2] = patch_bc[..., 2] * norm_mul * 0.54 * tone / warm_shift

        bc_out[:, x0:x1, :] = np.clip(graded, 0.0, 1.0)
        n_out[:, x0:x1, :] = patch_n
        orm_out[:, x0:x1, 0] = np.clip(patch_orm[..., 0], 0.48, 1.0)
        orm_out[:, x0:x1, 1] = np.clip(patch_orm[..., 1] * 1.18 + 0.08, 0.55, 0.88)
        orm_out[:, x0:x1, 2] = 0.0

    # Uniform chamfered plank grooves every 256px (modular wrap at x=0/2048)
    x_grid = np.arange(SIZE, dtype=np.float32)[None, :]
    phase = (x_grid % plank_w) / float(plank_w)
    signed_x = np.where(phase < 0.5, phase, phase - 1.0) * plank_w
    dist_x = np.abs(signed_x)
    seam_hw = 4.2
    vf = np.clip(1.0 - dist_x / seam_hw, 0.0, 1.0)
    vsmooth = 0.5 - 0.5 * np.cos(np.pi * vf)

    bc_out *= 1.0 - 0.44 * vsmooth[:, :, None]
    orm_out[:, :, 0] *= 1.0 - 0.48 * vsmooth
    orm_out[:, :, 1] = np.clip(orm_out[:, :, 1] + 0.10 * vsmooth, 0.0, 0.94)

    bevel = np.where((dist_x > 0.2) & (dist_x < seam_hw), np.sin(np.pi * vf), 0.0)
    nx_seam = np.where(signed_x >= 0.0, 0.72, -0.72) * bevel
    nz_seam = np.sqrt(np.maximum(0.25, 1.0 - nx_seam * nx_seam))
    vseam_n = np.broadcast_to(
        np.stack([np.clip(nx_seam * 0.5 + 0.5, 0.0, 1.0), np.full_like(nx_seam, 0.5), nz_seam * 0.5 + 0.5], axis=-1),
        (SIZE, SIZE, 3),
    )
    n_out = _blend_normals_dx(n_out, vseam_n, weight=0.85)

    _save_rgb(bc_out, out_dir / "T_FF_TimberPlanks_BaseColor.png")
    _save_rgb(n_out, out_dir / "T_FF_TimberPlanks_NormalDX.png")
    _save_rgb(orm_out, out_dir / "T_FF_TimberPlanks_ORM.png")
    print(f"[OK] T_FF_TimberPlanks -> {out_dir} mean_BC={bc_out.mean(axis=(0,1)).round(3)} edge_diff={_edge_diff(bc_out)}")


def generate_brass() -> None:
    src_dir = UE_READY / "Metal048B"
    out_dir = CUSTOM_DIR / "brass"
    src_bc = _load_rgb(src_dir / "T_Metal048B_BaseColor.png", SIZE)
    src_n = _load_rgb(src_dir / "T_Metal048B_NormalDX.png", SIZE)
    src_orm = _load_rgb(src_dir / "T_Metal048B_ORM.png", SIZE)

    tarnish_noise = _periodic_fbm(SIZE, seed=512, octaves=[(5, 0.5), (16, 0.35), (42, 0.15)])
    # Rich brushed antique brass: deeper warm amber-bronze gold with subtle patina modulation
    bc_out = np.empty_like(src_bc)
    tarnish = 1.0 - 0.22 * (1.0 - tarnish_noise)
    bc_out[..., 0] = np.clip(src_bc[..., 0] * 0.84 * tarnish, 0.0, 1.0)
    bc_out[..., 1] = np.clip(src_bc[..., 1] * 0.72 * tarnish, 0.0, 1.0)
    bc_out[..., 2] = np.clip(src_bc[..., 2] * 0.50 * tarnish, 0.0, 1.0)

    # Fine brushed metal roughness + subtle tarnished patina (R in 0.24..0.44 instead of overly mirror 0.14)
    ao = np.clip(src_orm[..., 0] * (0.86 + 0.14 * tarnish_noise), 0.78, 1.0)
    rough = np.clip(0.26 + 0.18 * (1.0 - tarnish_noise) + 0.28 * (src_orm[..., 1] - 0.144), 0.22, 0.46)
    metallic = np.clip(0.96 - 0.06 * (1.0 - tarnish_noise), 0.88, 0.98)
    orm_out = np.stack([ao, rough, metallic], axis=-1)

    _save_rgb(bc_out, out_dir / "T_FF_Brass_BaseColor.png")
    _save_rgb(src_n, out_dir / "T_FF_Brass_NormalDX.png")
    _save_rgb(orm_out, out_dir / "T_FF_Brass_ORM.png")
    print(f"[OK] T_FF_Brass -> {out_dir} mean_BC={bc_out.mean(axis=(0,1)).round(3)} edge_diff={_edge_diff(bc_out)}")


def generate_macro_variation() -> None:
    out_path = CUSTOM_DIR / "shared" / "T_FF_MacroVariation_Linear.png"
    m_size = 512
    # Three independent seamless channels centered tightly at 0.50 -> (chA + chB - 1.0) is zero-mean!
    r = _periodic_fbm(m_size, seed=901, octaves=[(2, 0.55), (3, 0.45)])
    g = _periodic_fbm(m_size, seed=902, octaves=[(4, 0.50), (6, 0.50)])
    b = _periodic_fbm(m_size, seed=903, octaves=[(8, 0.45), (12, 0.55)])
    # Stretch gently into [0.12, 0.88] while keeping exact mean = 0.50
    channels = []
    for ch in (r, g, b):
        centered = ch - float(ch.mean())
        scaled = 0.50 + centered * (0.14 / (float(centered.std()) + 1e-8))
        channels.append(np.clip(scaled, 0.10, 0.90))
    macro = np.stack(channels, axis=-1)
    _save_rgb(macro, out_path)
    print(f"[OK] T_FF_MacroVariation_Linear -> {out_path} mean={macro.mean(axis=(0,1)).round(3)} edge_diff={_edge_diff(macro)}")


def main() -> int:
    generate_wrought_iron()
    generate_timber_planks()
    generate_brass()
    generate_macro_variation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
