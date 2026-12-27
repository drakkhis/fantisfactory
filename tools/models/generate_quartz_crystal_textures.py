#!/usr/bin/env python3
"""
Generate seamlessly tiling 2048x2048 crystalline quartz PBR maps (DirectX NormalDX):
  assets/textures/custom/quartz_crystal/T_FF_QuartzCrystal_{BaseColor,NormalDX,ORM}.png
  Translucent-looking pearlescent pale-ice & soft rose-tinted faceted mineral crystal with
  crisp polygonal internal cleavage planes and vitreous polish (Roughness 0.16..0.30, Metallic 0.0).

Run:
  .venv/bin/python tools/models/generate_quartz_crystal_textures.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

MODELS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODELS_DIR))

from generate_base_material_textures import (  # noqa: E402
    CUSTOM_DIR,
    SIZE,
    _edge_diff,
    _height_to_normal_dx,
    _periodic_fbm,
    _save_rgb,
)


def _periodic_crystal_facets(size: int, n_cells: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (cell_tone, plane_height, edge_crack) all seamlessly periodic on [0, size)."""
    rng = np.random.default_rng(seed)
    pts = rng.random((n_cells, n_cells, 2), dtype=np.float32) * 0.72 + 0.14
    cell_val = rng.random((n_cells, n_cells), dtype=np.float32)
    cell_slope_x = rng.uniform(-0.85, 0.85, (n_cells, n_cells)).astype(np.float32)
    cell_slope_y = rng.uniform(-0.85, 0.85, (n_cells, n_cells)).astype(np.float32)

    gy, gx = np.meshgrid(
        np.linspace(0.0, float(n_cells), size, endpoint=False, dtype=np.float32),
        np.linspace(0.0, float(n_cells), size, endpoint=False, dtype=np.float32),
        indexing="ij",
    )
    iy = np.floor(gy).astype(np.int32)
    ix = np.floor(gx).astype(np.int32)

    d1 = np.full((size, size), 1e9, dtype=np.float32)
    d2 = np.full((size, size), 1e9, dtype=np.float32)
    best_val = np.zeros((size, size), dtype=np.float32)
    best_h = np.zeros((size, size), dtype=np.float32)

    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ny = (iy + dy) % n_cells
            nx = (ix + dx) % n_cells
            cy = (iy + dy) + pts[ny, nx, 0]
            cx = (ix + dx) + pts[ny, nx, 1]
            diff_y = gy - cy
            diff_x = gx - cx
            dist = np.sqrt(diff_y * diff_y + diff_x * diff_x)
            h_local = 0.5 + 0.25 * (cell_val[ny, nx] - 0.5) + 0.35 * (diff_x * cell_slope_x[ny, nx] + diff_y * cell_slope_y[ny, nx])

            m1 = dist < d1
            m2 = (~m1) & (dist < d2)
            d2 = np.where(m1, d1, np.where(m2, dist, d2))
            d1 = np.where(m1, dist, d1)
            best_val = np.where(m1, cell_val[ny, nx], best_val)
            best_h = np.where(m1, h_local, best_h)

    edge_dist = d2 - d1
    edge_crack = np.clip(1.0 - edge_dist / 0.09, 0.0, 1.0) ** 2
    return best_val, np.clip(best_h, 0.0, 1.0), edge_crack


def generate_quartz_crystal() -> None:
    cell_a, plane_a, crack_a = _periodic_crystal_facets(SIZE, n_cells=10, seed=5101)
    cell_b, plane_b, crack_b = _periodic_crystal_facets(SIZE, n_cells=22, seed=5102)
    milky_cloud = _periodic_fbm(SIZE, seed=5103, octaves=[(5, 0.50), (14, 0.30), (36, 0.20)])
    sparkle_vein = _periodic_fbm(SIZE, seed=5104, octaves=[(12, 0.45), (34, 0.35), (68, 0.20)])

    # Parallel periodic crystal prism striations
    u = np.linspace(0.0, 2.0 * math.pi, SIZE, endpoint=False, dtype=np.float32)
    uu, vv = np.meshgrid(u, u)
    striations = np.clip(
        0.5 + 0.30 * np.sin(18.0 * uu + 6.0 * vv + 1.6 * milky_cloud)
        + 0.16 * np.sin(42.0 * uu + 14.0 * vv + 0.8 * sparkle_vein),
        0.0,
        1.0,
    )

    crystal_h = np.clip(
        0.55 * plane_a + 0.25 * plane_b + 0.12 * striations + 0.08 * milky_cloud - 0.18 * crack_a - 0.08 * crack_b,
        0.0,
        1.0,
    )
    ndx_out = _height_to_normal_dx(crystal_h, strength=6.5)

    # Frosted pale-ice & delicate rose-lavender mineral crystal facets
    deep_ice = np.array([0.68, 0.75, 0.88], dtype=np.float32)
    rose_quartz = np.array([0.92, 0.82, 0.90], dtype=np.float32)
    pure_frost = np.array([0.98, 0.98, 1.00], dtype=np.float32)

    facet_mix = np.clip(0.32 + 0.48 * cell_a + 0.20 * milky_cloud - 0.12 * cell_b, 0.0, 1.0)[..., None]
    bc = deep_ice * (1.0 - facet_mix) + rose_quartz * facet_mix
    glint = np.clip((0.55 * plane_a + 0.25 * striations + 0.20 * sparkle_vein - 0.46) * 1.9, 0.0, 1.0)[..., None]
    bc = bc * (1.0 - glint) + pure_frost * glint
    # Bright milky fracture lines along polygonal internal cleavage planes
    veil = np.clip(0.65 * crack_a + 0.35 * crack_b, 0.0, 0.55)[..., None]
    bc = np.clip(bc * (1.0 - veil) + np.array([0.95, 0.96, 0.99], dtype=np.float32) * veil, 0.12, 0.99)

    ao = np.clip(0.92 + 0.08 * (1.0 - crack_a), 0.88, 1.0)
    rough = np.clip(0.16 + 0.08 * milky_cloud + 0.07 * crack_a, 0.16, 0.30)
    metallic = np.zeros_like(rough)
    orm_out = np.stack([ao, rough, metallic], axis=-1)

    out_dir = CUSTOM_DIR / "quartz_crystal"
    _save_rgb(bc, out_dir / "T_FF_QuartzCrystal_BaseColor.png")
    _save_rgb(ndx_out, out_dir / "T_FF_QuartzCrystal_NormalDX.png")
    _save_rgb(orm_out, out_dir / "T_FF_QuartzCrystal_ORM.png")
    print(
        f"[OK] T_FF_QuartzCrystal -> {out_dir} "
        f"mean_BC={bc.mean(axis=(0, 1)).round(3)} "
        f"rough=({rough.min():.2f}..{rough.max():.2f}) "
        f"edge_diff={tuple(round(x, 6) for x in _edge_diff(bc))}"
    )


if __name__ == "__main__":
    generate_quartz_crystal()
