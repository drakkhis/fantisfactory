#!/usr/bin/env python3
"""
Generate 2048x2048 PBR texture atlases (BaseColor, NormalDX, MREO) for Tier 7 Mk.5 Levitation Stream Belt:
  -> assets/textures/custom/levitation_belt_mk5/T_FF_LevitationBeltMk5_{BC,N,MREO}.png

UV Layout (exact U=0.500 atlas split matching MM_ConveyorBelt / MI_ConveyorBelt_Mk5_01):
  - Left half (U in [0.0, 0.5], stationary):
      U in [0.000, 0.375] (x=0..767):   Obsidian-DarkBasalt rail housing + gleaming Sun-Gold
                                         rail crown + glowing Arcane Cyan stabilizer emitter seams.
      U in [0.375, 0.500] (x=768..1023): Sun-Gold & Mithril levitation anchor plates & rivets.
  - Right half (U in [0.5, 1.0], scrolling):
      512px vertical period (4 tiles across 2048px, dV = 0.25) deep astral-sapphire channel
      carrying a luminous Arcane Cyan & Sun-Gold levitation rune stream and forward-pointing
      glowing force chevrons written to MREO Blue channel (B = EmissiveMask).

Strict Invariants:
  - Alpha = 255 locked everywhere in BC so FICSIT paint never tints belt hardware orange.
  - DirectX Normal orientation (+Y = green down).
  - MREO channels: R=Metallic, G=Roughness, B=EmissiveMask, A=AO.

Run:
  .venv/bin/python tools/models/generate_t7_belt_textures.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

MODELS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODELS_DIR))

import generate_t4_belt_and_tube_textures as t4_tex  # noqa: E402

REPO_ROOT = MODELS_DIR.parents[1]
BASALT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "dark_basalt"
GOLD_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "sungold"
STEEL_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "Metal055A"
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "levitation_belt_mk5"

SIZE = 2048


def _generate_levitation_belt_mk5() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    basalt_bc = t4_tex._load_rgb(BASALT_DIR / "T_FF_DarkBasalt_BaseColor.png")
    basalt_n = t4_tex._load_rgb(BASALT_DIR / "T_FF_DarkBasalt_NormalDX.png")
    basalt_orm = t4_tex._load_rgb(BASALT_DIR / "T_FF_DarkBasalt_ORM.png")

    gold_bc = t4_tex._load_rgb(GOLD_DIR / "T_FF_SunGold_BaseColor.png")
    gold_n = t4_tex._load_rgb(GOLD_DIR / "T_FF_SunGold_NormalDX.png")
    gold_orm = t4_tex._load_rgb(GOLD_DIR / "T_FF_SunGold_ORM.png")

    steel_bc = t4_tex._load_rgb(STEEL_DIR / "T_Metal055A_BaseColor.png")
    steel_n = t4_tex._load_rgb(STEEL_DIR / "T_Metal055A_NormalDX.png")
    steel_orm = t4_tex._load_rgb(STEEL_DIR / "T_Metal055A_ORM.png")

    bc_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    bc_out[..., 3] = 1.0  # Alpha=255 locked everywhere
    n_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    n_out[..., 2] = 1.0
    mreo_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    mreo_out[..., 3] = 1.0

    # 1. Stationary Side Rails (x=0..767, U in [0.000, 0.375])
    rail_x = np.arange(768, dtype=np.float32)[None, :]
    skysilver_band = np.clip((rail_x - 145.0) / 20.0, 0.0, 1.0) * np.clip((575.0 - rail_x) / 20.0, 0.0, 1.0)
    gold_lip = np.clip((rail_x - 580.0) / 16.0, 0.0, 1.0) * np.clip((742.0 - rail_x) / 18.0, 0.0, 1.0)

    rail_bc = np.clip(basalt_bc[:, :768, :] * 0.68, 0.03, 0.22)
    rail_bc = rail_bc * (1.0 - skysilver_band[:, :, None]) + np.clip(steel_bc[:, :768, :] * 1.18, 0.30, 0.88) * skysilver_band[:, :, None]
    rail_bc = rail_bc * (1.0 - gold_lip[:, :, None]) + np.clip(gold_bc[:, :768, :] * 1.08, 0.36, 0.94) * gold_lip[:, :, None]

    rail_n = t4_tex._blend_normals_dx(steel_n[:, :768, :], basalt_n[:, :768, :], 0.40)
    rail_ao = np.clip(basalt_orm[:, :768, 0] * (1.0 - 0.5 * skysilver_band) + steel_orm[:, :768, 0] * 0.5 * skysilver_band, 0.55, 1.0)
    rail_r = np.clip(
        basalt_orm[:, :768, 1] * (1.0 - skysilver_band - gold_lip)
        + np.clip(steel_orm[:, :768, 1], 0.14, 0.34) * skysilver_band
        + np.clip(gold_orm[:, :768, 1], 0.14, 0.28) * gold_lip,
        0.14,
        0.64,
    )
    rail_m = np.broadcast_to(np.clip(0.14 + 0.80 * np.maximum(skysilver_band, gold_lip), 0.14, 0.96), (SIZE, 768)).copy()

    for cx in (160.0, 578.0):
        dc = np.abs(rail_x - cx)
        cf = np.clip(1.0 - dc / 8.0, 0.0, 1.0)
        cs = 0.5 - 0.5 * np.cos(np.pi * cf)
        rail_bc *= (1.0 - 0.44 * cs)[:, :, None]
        rail_ao *= 1.0 - 0.45 * cs

    y_r = np.arange(SIZE, dtype=np.float32)[:, None]
    lap_ph = (y_r % 512.0) / 512.0
    lap_s = np.where(lap_ph < 0.5, lap_ph, lap_ph - 1.0) * 512.0
    lf = np.clip(1.0 - np.abs(lap_s) / 6.0, 0.0, 1.0)
    ls = 0.5 - 0.5 * np.cos(np.pi * lf)
    rail_bc *= (1.0 - 0.40 * ls)[:, :, None]
    rail_ao *= 1.0 - 0.42 * ls

    # Bright Arcane Cyan emitter conduit seam on rail lip (x=660..676)
    rune_rail = (np.abs(rail_x - 668.0) < 8.0) & (np.abs(lap_s) > 36.0)
    rail_em = np.where(rune_rail, 0.78, 0.0).astype(np.float32)
    rail_bc = np.where(rune_rail[:, :, None], np.array([0.24, 0.92, 1.0], dtype=np.float32)[None, None, :], rail_bc)

    rail_rivets = [(rx, float(ry)) for ry in range(64, SIZE, 128) for rx in (270.0, 480.0)]
    t4_tex._stamp_rivets(
        rail_bc,
        rail_n,
        rail_ao,
        rail_r,
        rail_m,
        rail_rivets,
        radius=19.0,
        rivet_rgb=(0.95, 0.76, 0.30),
        rivet_metal=0.96,
        rivet_rough=0.20,
    )
    bc_out[:, :768, :3] = rail_bc
    n_out[:, :768, :] = rail_n
    mreo_out[:, :768, 0] = rail_m
    mreo_out[:, :768, 1] = rail_r
    mreo_out[:, :768, 2] = rail_em
    mreo_out[:, :768, 3] = rail_ao

    # 2. Stationary Hardware Straps (x=768..1023, U in [0.375, 0.500])
    hw_bc = np.clip(steel_bc[:, :256, :] * 0.65 + gold_bc[:, :256, :] * 0.42, 0.16, 0.88)
    hw_n = t4_tex._blend_normals_dx(steel_n[:, :256, :], gold_n[:, :256, :], 0.40)
    hw_ao = np.clip(steel_orm[:, :256, 0], 0.56, 1.0)
    hw_r = np.clip(steel_orm[:, :256, 1], 0.18, 0.38)
    hw_m = np.full((SIZE, 256), 0.94, dtype=np.float32)
    hw_rivets = [(rx, float(ry)) for ry in range(128, SIZE, 256) for rx in (72.0, 184.0)]
    t4_tex._stamp_rivets(
        hw_bc,
        hw_n,
        hw_ao,
        hw_r,
        hw_m,
        hw_rivets,
        radius=22.0,
        rivet_rgb=(0.94, 0.75, 0.28),
        rivet_metal=0.96,
        rivet_rough=0.20,
    )
    bc_out[:, 768:1024, :3] = hw_bc
    n_out[:, 768:1024, :] = hw_n
    mreo_out[:, 768:1024, 0] = hw_m
    mreo_out[:, 768:1024, 1] = hw_r
    mreo_out[:, 768:1024, 3] = hw_ao

    # 3. Scrolling Levitation Light Stream Belt (x=1024..2047, U in [0.500, 1.000], 512px periodic)
    tile_h, tile_w = 512, 1024
    rot_gd_bc = np.rot90(gold_bc[:tile_w, :tile_h, :], k=1)
    rot_gd_n = t4_tex._rotate_ndx_90ccw(gold_n[:tile_w, :tile_h, :])
    rot_gd_orm = np.rot90(gold_orm[:tile_w, :tile_h, :], k=1)
    rot_ba_bc = np.rot90(basalt_bc[:tile_w, :tile_h, :], k=1)
    rot_ba_n = t4_tex._rotate_ndx_90ccw(basalt_n[:tile_w, :tile_h, :])

    y_t = np.arange(tile_h, dtype=np.float32)[:, None]
    blend_w = 0.5 - 0.5 * np.cos(2.0 * np.pi * y_t / float(tile_h))
    tile_gd_bc = rot_gd_bc * blend_w[:, :, None] + np.roll(rot_gd_bc, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])
    tile_ba_bc = rot_ba_bc * blend_w[:, :, None] + np.roll(rot_ba_bc, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])
    tile_gd_n = t4_tex._blend_normals_dx(rot_gd_n, np.roll(rot_gd_n, tile_h // 2, axis=0), 0.5)
    tile_ba_n = t4_tex._blend_normals_dx(rot_ba_n, np.roll(rot_ba_n, tile_h // 2, axis=0), 0.5)
    tile_gd_orm = rot_gd_orm * blend_w[:, :, None] + np.roll(rot_gd_orm, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])

    x_loc = np.arange(tile_w, dtype=np.float32)[None, :]
    dx_c = np.abs(x_loc - 512.0)

    # Outer gilded runic containment trim + deep sapphire-obsidian trough
    in_gold_edge = (x_loc < 78.0) | (x_loc >= 946.0)
    in_silver_edge = ((x_loc >= 78.0) & (x_loc < 138.0)) | ((x_loc >= 886.0) & (x_loc < 946.0))
    stream_glow = np.exp(-((dx_c / 215.0) ** 2))
    side_ribbons = np.exp(-(((dx_c - 305.0) / 26.0) ** 2))

    # Astral sapphire/obsidian energy trough base
    trough_bc = np.clip(tile_ba_bc * 0.35 + np.array([0.04, 0.14, 0.24], dtype=np.float32)[None, None, :], 0.03, 0.34)
    stream_rgb = np.array([0.18, 0.86, 1.00], dtype=np.float32)[None, None, :]
    gold_rgb = np.array([1.00, 0.80, 0.28], dtype=np.float32)[None, None, :]

    tile_bc = trough_bc * (1.0 - 0.72 * stream_glow[:, :, None]) + stream_rgb * (0.72 * stream_glow[:, :, None])
    tile_bc = tile_bc * (1.0 - 0.65 * side_ribbons[:, :, None]) + gold_rgb * (0.65 * side_ribbons[:, :, None])
    tile_bc = np.where(in_silver_edge[:, :, None], np.array([0.62, 0.74, 0.84], dtype=np.float32)[None, None, :], tile_bc)
    tile_bc = np.where(in_gold_edge[:, :, None], np.clip(tile_gd_bc * 1.08, 0.32, 0.92), tile_bc)

    tile_n = np.broadcast_to(np.where(in_gold_edge[:, :, None], tile_gd_n, tile_ba_n), (tile_h, tile_w, 3)).copy()
    tile_ao = np.broadcast_to(np.where(in_gold_edge, np.clip(tile_gd_orm[..., 0], 0.65, 1.0), np.full((tile_h, tile_w), 0.88, dtype=np.float32)), (tile_h, tile_w)).copy()
    tile_r = np.broadcast_to(np.where(in_gold_edge | in_silver_edge, 0.20, np.clip(0.32 - 0.16 * stream_glow, 0.12, 0.36)), (tile_h, tile_w)).astype(np.float32).copy()
    tile_m = np.broadcast_to(np.where(in_gold_edge | in_silver_edge, 0.96, 0.22), (tile_h, tile_w)).astype(np.float32).copy()

    # Soft continuous energy glow + crisp multi-chevron levitation waves (4x per 512px)
    wave_y = 0.10 * np.sin(2.0 * np.pi * (y_t * 4.0 / float(tile_h)))
    tile_em = np.clip(0.38 * stream_glow + 0.52 * side_ribbons + 0.08 * wave_y, 0.0, 0.90).astype(np.float32)
    tile_em = np.where(in_gold_edge | in_silver_edge, 0.0, tile_em)

    for cy_c in (64.0, 192.0, 320.0, 448.0):
        dy_wrap = ((y_t - cy_c + tile_h * 0.5) % tile_h) - tile_h * 0.5
        arm_y = dy_wrap + dx_c * 0.48 - 30.0
        chev_core = (dx_c < 220.0) & (np.abs(arm_y) < 12.0)
        chev_halo = (dx_c < 236.0) & (np.abs(arm_y) >= 12.0) & (np.abs(arm_y) < 20.0)
        tile_bc = np.where(chev_halo[:, :, None], np.clip(tile_gd_bc * 1.12, 0.40, 0.96), tile_bc)
        tile_bc = np.where(chev_core[:, :, None], np.array([0.45, 0.98, 1.0], dtype=np.float32)[None, None, :], tile_bc)
        tile_em = np.where(chev_halo, np.maximum(tile_em, 0.72), tile_em)
        tile_em = np.where(chev_core, 1.0, tile_em)

    bc_out[:, 1024:, :3] = np.tile(tile_bc, (4, 1, 1))
    n_out[:, 1024:, :] = np.tile(tile_n, (4, 1, 1))
    mreo_out[:, 1024:, 0] = np.tile(tile_m, (4, 1))
    mreo_out[:, 1024:, 1] = np.tile(tile_r, (4, 1))
    mreo_out[:, 1024:, 2] = np.tile(tile_em, (4, 1))
    mreo_out[:, 1024:, 3] = np.tile(tile_ao, (4, 1))
    # Selective MM_ConveyorBelt paint masks: rails=Primary (96/255), plates=Secondary (0), stream/emissives=Unpainted (255)
    bc_out[:, :768, 3] = 96.0 / 255.0
    bc_out[:, 768:1024, 3] = 0.0
    bc_out[:, 1024:, 3] = 1.0
    bc_out[..., 3] = np.where(mreo_out[..., 2] > 0.05, 1.0, bc_out[..., 3])

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    assert int(bc_u8[:, 768:1024, 3].max()) == 0 and int(bc_u8[:, 1024:, 3].min()) == 255, "Unexpected belt paint mask bands"
    assert float(np.abs(bc_out[0, 1024:, :3] - bc_out[512, 1024:, :3]).max()) < 0.015, "512px V periodicity failed"

    Image.fromarray(bc_u8, "RGBA").save(OUT_DIR / "T_FF_LevitationBeltMk5_BC.png", optimize=True)
    Image.fromarray((np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        OUT_DIR / "T_FF_LevitationBeltMk5_N.png", optimize=True
    )
    Image.fromarray((np.clip(mreo_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGBA").save(
        OUT_DIR / "T_FF_LevitationBeltMk5_MREO.png", optimize=True
    )
    print(f"[OK] Generated Mk.5 Levitation Belt PBR atlas -> {OUT_DIR} (alpha_min={bc_u8[..., 3].min()}, em_max={mreo_out[..., 2].max():.2f})")


def main() -> int:
    _generate_levitation_belt_mk5()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
