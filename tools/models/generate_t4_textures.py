#!/usr/bin/env python3
"""
Generate seamlessly tiling 2048x2048 Tier 4 PBR texture sets (DirectX NormalDX):
  1. assets/textures/custom/sungold/T_FF_SunGold_{BaseColor,NormalDX,ORM}.png
     Hammered 24k solar gold with subtle goldsmith filigree chasing (Metallic ~0.94, Roughness 0.20..0.42).
  2. assets/textures/custom/brimstone/T_FF_Brimstone_{BaseColor,NormalDX,ORM}.png
     Bright yellow-amber crystalline sulfur prisms over volcanic basalt seams (Metallic 0.0, Roughness 0.26..0.65).
  3. assets/textures/custom/mahogany/T_FF_Mahogany_{BaseColor,NormalDX,ORM}.png
     Varnished reddish-brown mahogany cabinet grain (Metallic 0.0, Roughness 0.28..0.52).

Run:
  .venv/bin/python tools/models/generate_t4_textures.py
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
    UE_READY,
    _blend_normals_dx,
    _edge_diff,
    _height_to_normal_dx,
    _load_rgb,
    _periodic_fbm,
    _periodic_voronoi_dimples,
    _save_rgb,
)


def _save_pbr_set(prefix: str, folder: str, bc: np.ndarray, ndx: np.ndarray, orm: np.ndarray) -> None:
    out_dir = CUSTOM_DIR / folder
    _save_rgb(bc, out_dir / f"{prefix}_BaseColor.png")
    _save_rgb(ndx, out_dir / f"{prefix}_NormalDX.png")
    _save_rgb(orm, out_dir / f"{prefix}_ORM.png")
    print(
        f"[OK] {prefix} -> {out_dir} "
        f"mean_BC={bc.mean(axis=(0, 1)).round(3)} "
        f"rough=({orm[..., 1].min():.2f}..{orm[..., 1].max():.2f}) "
        f"metal={orm[..., 2].mean():.2f} "
        f"edge_diff={tuple(round(x, 5) for x in _edge_diff(bc))}"
    )


def generate_sungold() -> None:
    src_dir = UE_READY / "Metal048B"
    src_bc = _load_rgb(src_dir / "T_Metal048B_BaseColor.png", SIZE)
    src_n = _load_rgb(src_dir / "T_Metal048B_NormalDX.png", SIZE)
    src_orm = _load_rgb(src_dir / "T_Metal048B_ORM.png", SIZE)

    bowl_a, _ = _periodic_voronoi_dimples(SIZE, n_cells=18, jitter=0.42, seed=4101)
    bowl_b, _ = _periodic_voronoi_dimples(SIZE, n_cells=32, jitter=0.44, seed=4102)
    chasing = _periodic_fbm(SIZE, seed=4103, octaves=[(6, 0.45), (16, 0.35), (42, 0.20)])
    burnish = _periodic_fbm(SIZE, seed=4104, octaves=[(8, 0.50), (24, 0.50)])

    peen_a = 1.0 - (1.0 - np.clip(bowl_a, 0.0, 1.0)) ** 2
    peen_b = 1.0 - (1.0 - np.clip(bowl_b, 0.0, 1.0)) ** 2
    height = 0.40 * peen_a + 0.28 * peen_b + 0.32 * chasing
    chase_n = _height_to_normal_dx(height, strength=10.5)
    ndx_out = _blend_normals_dx(src_n, chase_n, weight=0.62)

    lum = src_bc[..., 0] * 0.30 + src_bc[..., 1] * 0.55 + src_bc[..., 2] * 0.15
    gold_high = np.array([0.97, 0.76, 0.22], dtype=np.float32)
    gold_warm = np.array([0.78, 0.52, 0.12], dtype=np.float32)
    mix_t = np.clip(0.35 + 0.42 * burnish + 0.28 * (lum - 0.50), 0.0, 1.0)[..., None]
    bc_out = np.clip(gold_warm * (1.0 - mix_t) + gold_high * mix_t, 0.08, 0.99)
    # Darken recessed chasing dimples slightly for hand-worked guildsmith gold
    crease = np.clip(0.88 + 0.14 * (peen_a * 0.6 + chasing * 0.4), 0.78, 1.04)[..., None]
    bc_out = np.clip(bc_out * crease, 0.08, 0.99)

    ao = np.clip(src_orm[..., 0] * (0.86 + 0.14 * peen_a), 0.65, 1.0)
    rough = np.clip(0.21 + 0.17 * (1.0 - burnish) + 0.16 * (src_orm[..., 1] - 0.22), 0.20, 0.42)
    metallic = np.clip(0.95 - 0.05 * (1.0 - burnish), 0.89, 0.98)
    _save_pbr_set("T_FF_SunGold", "sungold", bc_out, ndx_out, np.stack([ao, rough, metallic], axis=-1))


def generate_brimstone() -> None:
    rock_dir = UE_READY / "Rock064"
    rock_n = _load_rgb(rock_dir / "T_Rock064_NormalDX.png", SIZE)
    rock_orm = _load_rgb(rock_dir / "T_Rock064_ORM.png", SIZE)

    bowl_c, ridge_c = _periodic_voronoi_dimples(SIZE, n_cells=10, jitter=0.45, seed=4201)
    bowl_f, ridge_f = _periodic_voronoi_dimples(SIZE, n_cells=22, jitter=0.42, seed=4202)
    vein_noise = _periodic_fbm(SIZE, seed=4203, octaves=[(5, 0.45), (14, 0.35), (48, 0.20)])
    crystal_tint = _periodic_fbm(SIZE, seed=4204, octaves=[(10, 0.5), (30, 0.5)])

    #Sharp crystalline prism ridges vs deep volcanic ash crevices
    facet_h = 0.55 * (1.0 - bowl_c) + 0.25 * (1.0 - bowl_f) + 0.20 * vein_noise
    cleft = np.clip(ridge_c * 0.72 + ridge_f * 0.35 - 0.18, 0.0, 1.0)
    crystal_h = np.clip(facet_h * (1.0 - 0.65 * cleft), 0.0, 1.0)
    crystal_n = _height_to_normal_dx(crystal_h, strength=18.0)
    ndx_out = _blend_normals_dx(crystal_n, rock_n, weight=0.28)

    c_canary = np.array([0.96, 0.83, 0.12], dtype=np.float32)
    c_amber = np.array([0.84, 0.55, 0.06], dtype=np.float32)
    c_ash = np.array([0.16, 0.13, 0.09], dtype=np.float32)

    body = c_amber * (1.0 - crystal_tint[..., None]) + c_canary * crystal_tint[..., None]
    bc_out = body * (1.0 - cleft[..., None] * 0.78) + c_ash * (cleft[..., None] * 0.78)
    bc_out = np.clip(bc_out * (0.85 + 0.22 * vein_noise[..., None]), 0.06, 0.99)

    ao = np.clip((1.0 - 0.42 * cleft) * (0.78 + 0.22 * rock_orm[..., 0]), 0.38, 1.0)
    rough = np.clip(0.26 + 0.18 * (1.0 - crystal_tint) + 0.24 * cleft, 0.26, 0.65)
    metallic = np.zeros_like(rough)
    _save_pbr_set("T_FF_Brimstone", "brimstone", bc_out, ndx_out, np.stack([ao, rough, metallic], axis=-1))


def generate_mahogany() -> None:
    src_plank_n = _load_rgb(CUSTOM_DIR / "timber_planks" / "T_FF_TimberPlanks_NormalDX.png", SIZE)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    u = xx / float(SIZE)
    v = yy / float(SIZE)

    warp_x = _periodic_fbm(SIZE, seed=4301, octaves=[(3, 0.60), (8, 0.40)])
    warp_y = _periodic_fbm(SIZE, seed=4302, octaves=[(5, 0.55), (14, 0.45)])
    pores = _periodic_fbm(SIZE, seed=4303, octaves=[(36, 0.45), (96, 0.55)])
    macro_heart = _periodic_fbm(SIZE, seed=4304, octaves=[(2, 0.60), (5, 0.40)])

    # Seamless cathedral hardwood ring waves along vertical V axis
    ring_phase = 2.0 * math.pi * (9.0 * u + 1.15 * (warp_x - 0.5) + 0.38 * np.sin(2.0 * math.pi * 2.0 * v + 3.0 * warp_y))
    ring_wave = 0.5 + 0.5 * np.sin(ring_phase)
    fine_grain = 0.5 + 0.5 * np.sin(ring_phase * 3.0 + 2.2 * pores)
    grain = np.clip(0.60 * ring_wave + 0.25 * fine_grain + 0.15 * pores, 0.0, 1.0)

    mahog_dark = np.array([0.23, 0.06, 0.035], dtype=np.float32)
    mahog_mid = np.array([0.41, 0.125, 0.062], dtype=np.float32)
    mahog_rich = np.array([0.54, 0.19, 0.088], dtype=np.float32)

    bc_out = mahog_dark * (1.0 - grain[..., None]) + mahog_mid * grain[..., None]
    sat_blend = np.clip((macro_heart - 0.35) * 1.4, 0.0, 1.0)[..., None]
    bc_out = np.clip(bc_out * (1.0 - 0.45 * sat_blend) + mahog_rich * (0.45 * sat_blend), 0.06, 0.90)

    height = 0.62 * grain + 0.38 * pores
    grain_n = _height_to_normal_dx(height, strength=6.5)
    ndx_out = _blend_normals_dx(grain_n, src_plank_n, weight=0.18)

    ao = np.clip(0.84 + 0.16 * grain, 0.68, 1.0)
    rough = np.clip(0.28 + 0.16 * (1.0 - grain) + 0.08 * (1.0 - macro_heart), 0.28, 0.52)
    metallic = np.zeros_like(rough)
    _save_pbr_set("T_FF_Mahogany", "mahogany", bc_out, ndx_out, np.stack([ao, rough, metallic], axis=-1))


def main() -> int:
    generate_sungold()
    generate_brimstone()
    generate_mahogany()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
