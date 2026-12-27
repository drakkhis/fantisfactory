#!/usr/bin/env python3
"""
Generate 2048x2048 PBR texture atlases (BaseColor, NormalDX, MREO) for Tier 9 Mk.6 Astral Light Conduit:
  -> assets/textures/custom/astral_conduit_mk6/T_FF_AstralConduitMk6_{BC,N,MREO}.png

UV Layout (exact U=0.500 atlas split matching MM_ConveyorBelt / MI_ConveyorBelt_Mk6_01):
  - Left half (U in [0.0, 0.5], stationary):
      U in [0.000, 0.375] (x=0..767):   Obsidian-Basalt & Mithril outer bevel rail + chased Sun-Gold
                                         rail crown + glowing Starlight & Aurora edge emitter channels.
      U in [0.375, 0.500] (x=768..1023): Sun-Gold & Mithril celestial anchor straps & dome rivets.
  - Right half (U in [0.5, 1.0], scrolling):
      512px vertical period (4 tiles across 2048px, dV = 0.25) luminous deep-indigo celestial void
      channel carrying a radiant Celestial Starlight white-gold central beam, twin Aurora Teal &
      Astral Violet harmonic rune lanes, and crisp forward-pointing light chevrons written to MREO.B.

Strict Invariants:
  - Alpha = 255 locked everywhere in BC so FICSIT paint never tints belt hardware orange.
  - DirectX Normal orientation (+Y = green down).
  - MREO channels: R=Metallic, G=Roughness, B=EmissiveMask, A=AO.

Run:
  .venv/bin/python tools/models/generate_t9_belt_textures.py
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
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "astral_conduit_mk6"

SIZE = 2048


def _generate_astral_conduit_mk6() -> None:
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

    # 1. Stationary Outer Obsidian, Mithril & Chased Sun-Gold Side Rails (x=0..767, U in [0.000, 0.375])
    rail_x = np.arange(768, dtype=np.float32)[None, :]
    mithril_band = np.clip((rail_x - 135.0) / 18.0, 0.0, 1.0) * np.clip((555.0 - rail_x) / 18.0, 0.0, 1.0)
    gold_crown = np.clip((rail_x - 560.0) / 16.0, 0.0, 1.0) * np.clip((748.0 - rail_x) / 16.0, 0.0, 1.0)

    rail_bc = np.clip(basalt_bc[:, :768, :] * 0.58, 0.02, 0.18)
    rail_bc = rail_bc * (1.0 - mithril_band[:, :, None]) + np.clip(steel_bc[:, :768, :] * 1.24, 0.34, 0.90) * mithril_band[:, :, None]
    rail_bc = rail_bc * (1.0 - gold_crown[:, :, None]) + np.clip(gold_bc[:, :768, :] * 1.12, 0.38, 0.96) * gold_crown[:, :, None]

    rail_n = t4_tex._blend_normals_dx(steel_n[:, :768, :], basalt_n[:, :768, :], 0.35)
    rail_n = t4_tex._blend_normals_dx(rail_n, gold_n[:, :768, :], 0.35 * gold_crown)
    rail_ao = np.clip(
        basalt_orm[:, :768, 0] * (1.0 - 0.5 * mithril_band) + steel_orm[:, :768, 0] * 0.5 * mithril_band,
        0.58,
        1.0,
    )
    rail_r = np.clip(
        basalt_orm[:, :768, 1] * (1.0 - mithril_band - gold_crown)
        + np.clip(steel_orm[:, :768, 1], 0.12, 0.30) * mithril_band
        + np.clip(gold_orm[:, :768, 1], 0.12, 0.24) * gold_crown,
        0.12,
        0.60,
    )
    rail_m = np.broadcast_to(np.clip(0.16 + 0.80 * np.maximum(mithril_band, gold_crown), 0.16, 0.96), (SIZE, 768)).copy()

    # Crisp panel grooves
    for cx in (148.0, 558.0):
        dc = np.abs(rail_x - cx)
        cf = np.clip(1.0 - dc / 8.0, 0.0, 1.0)
        cs = 0.5 - 0.5 * np.cos(np.pi * cf)
        rail_bc *= (1.0 - 0.48 * cs)[:, :, None]
        rail_ao *= 1.0 - 0.46 * cs

    y_r = np.arange(SIZE, dtype=np.float32)[:, None]
    lap_ph = (y_r % 512.0) / 512.0
    lap_s = np.where(lap_ph < 0.5, lap_ph, lap_ph - 1.0) * 512.0
    lf = np.clip(1.0 - np.abs(lap_s) / 6.0, 0.0, 1.0)
    ls = 0.5 - 0.5 * np.cos(np.pi * lf)
    rail_bc *= (1.0 - 0.42 * ls)[:, :, None]
    rail_ao *= 1.0 - 0.44 * ls

    # Twin glowing Starlight (outer crown x=664) & Aurora Teal (inner edge x=430) emitter seams
    star_seam = (np.abs(rail_x - 664.0) < 8.5) & (np.abs(lap_s) > 28.0)
    aurora_seam = (np.abs(rail_x - 432.0) < 6.0) & (np.abs(lap_s) > 42.0)
    rail_em = np.where(star_seam, 0.92, np.where(aurora_seam, 0.78, 0.0)).astype(np.float32)
    rail_bc = np.where(star_seam[:, :, None], np.array([1.00, 0.96, 0.84], dtype=np.float32)[None, None, :], rail_bc)
    rail_bc = np.where(aurora_seam[:, :, None], np.array([0.16, 1.00, 0.80], dtype=np.float32)[None, None, :], rail_bc)

    rail_rivets = [(rx, float(ry)) for ry in range(64, SIZE, 128) for rx in (250.0, 500.0)]
    t4_tex._stamp_rivets(
        rail_bc,
        rail_n,
        rail_ao,
        rail_r,
        rail_m,
        rail_rivets,
        radius=18.0,
        rivet_rgb=(0.98, 0.80, 0.34),
        rivet_metal=0.96,
        rivet_rough=0.18,
    )
    bc_out[:, :768, :3] = rail_bc
    n_out[:, :768, :] = rail_n
    mreo_out[:, :768, 0] = rail_m
    mreo_out[:, :768, 1] = rail_r
    mreo_out[:, :768, 2] = rail_em
    mreo_out[:, :768, 3] = rail_ao

    # 2. Stationary Celestial Hardware Straps & Finials (x=768..1023, U in [0.375, 0.500])
    hw_bc = np.clip(steel_bc[:, :256, :] * 0.56 + gold_bc[:, :256, :] * 0.52, 0.20, 0.92)
    hw_n = t4_tex._blend_normals_dx(steel_n[:, :256, :], gold_n[:, :256, :], 0.45)
    hw_ao = np.clip(steel_orm[:, :256, 0], 0.58, 1.0)
    hw_r = np.clip(steel_orm[:, :256, 1], 0.16, 0.34)
    hw_m = np.full((SIZE, 256), 0.95, dtype=np.float32)
    hw_x = np.arange(256, dtype=np.float32)[None, :]
    hw_seam = (np.abs(hw_x - 128.0) < 6.0) & ((y_r % 256.0) > 36.0) & ((y_r % 256.0) < 220.0)
    hw_em = np.where(hw_seam, 0.72, 0.0).astype(np.float32)
    hw_bc = np.where(hw_seam[:, :, None], np.array([0.84, 0.94, 1.00], dtype=np.float32)[None, None, :], hw_bc)
    hw_rivets = [(rx, float(ry)) for ry in range(128, SIZE, 256) for rx in (58.0, 198.0)]
    t4_tex._stamp_rivets(
        hw_bc,
        hw_n,
        hw_ao,
        hw_r,
        hw_m,
        hw_rivets,
        radius=20.0,
        rivet_rgb=(0.98, 0.80, 0.34),
        rivet_metal=0.96,
        rivet_rough=0.18,
    )
    bc_out[:, 768:1024, :3] = hw_bc
    n_out[:, 768:1024, :] = hw_n
    mreo_out[:, 768:1024, 0] = hw_m
    mreo_out[:, 768:1024, 1] = hw_r
    mreo_out[:, 768:1024, 2] = hw_em
    mreo_out[:, 768:1024, 3] = hw_ao

    # 3. Scrolling Astral Light Conduit Stream (x=1024..2047, U in [0.500, 1.000], 512px V period)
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

    # Outer Sun-Gold & Mithril border trim + deep celestial indigo void channel
    in_gold_edge = (x_loc < 72.0) | (x_loc >= 952.0)
    in_mithril_edge = ((x_loc >= 72.0) & (x_loc < 126.0)) | ((x_loc >= 898.0) & (x_loc < 952.0))

    starlight_core = np.exp(-((dx_c / 145.0) ** 2))
    aurora_lanes = np.exp(-(((dx_c - 235.0) / 28.0) ** 2))
    violet_lanes = np.exp(-(((dx_c - 325.0) / 24.0) ** 2))

    void_base_bc = np.clip(tile_ba_bc * 0.25 + np.array([0.05, 0.03, 0.14], dtype=np.float32)[None, None, :], 0.02, 0.22)
    star_rgb = np.array([1.00, 0.96, 0.84], dtype=np.float32)[None, None, :]
    aurora_rgb = np.array([0.14, 1.00, 0.78], dtype=np.float32)[None, None, :]
    violet_rgb = np.array([0.62, 0.16, 1.00], dtype=np.float32)[None, None, :]

    tile_bc = void_base_bc * (1.0 - 0.86 * starlight_core[:, :, None]) + star_rgb * (0.86 * starlight_core[:, :, None])
    tile_bc = tile_bc * (1.0 - 0.78 * aurora_lanes[:, :, None]) + aurora_rgb * (0.78 * aurora_lanes[:, :, None])
    tile_bc = tile_bc * (1.0 - 0.74 * violet_lanes[:, :, None]) + violet_rgb * (0.74 * violet_lanes[:, :, None])
    tile_bc = np.where(in_mithril_edge[:, :, None], np.array([0.68, 0.78, 0.88], dtype=np.float32)[None, None, :], tile_bc)
    tile_bc = np.where(in_gold_edge[:, :, None], np.clip(tile_gd_bc * 1.12, 0.36, 0.96), tile_bc)

    tile_n = np.broadcast_to(np.where(in_gold_edge[:, :, None], tile_gd_n, tile_ba_n), (tile_h, tile_w, 3)).copy()
    tile_ao = np.broadcast_to(
        np.where(in_gold_edge, np.clip(tile_gd_orm[..., 0], 0.68, 1.0), np.full((tile_h, tile_w), 0.92, dtype=np.float32)),
        (tile_h, tile_w),
    ).copy()
    tile_r = np.broadcast_to(
        np.where(in_gold_edge | in_mithril_edge, 0.18, np.clip(0.28 - 0.16 * starlight_core, 0.10, 0.30)),
        (tile_h, tile_w),
    ).astype(np.float32).copy()
    tile_m = np.broadcast_to(np.where(in_gold_edge | in_mithril_edge, 0.96, 0.25), (tile_h, tile_w)).astype(np.float32).copy()

    # Periodic harmonic wave pulse + 4 crisp forward-pointing starlight-gold chevrons per 512px tile
    wave_y = 0.5 + 0.5 * np.sin(2.0 * np.pi * (y_t * 4.0 / float(tile_h)))
    rune_dashes = ((y_t % 128.0) > 22.0) & ((y_t % 128.0) < 106.0)
    tile_em = np.clip(
        0.52 * starlight_core
        + 0.62 * aurora_lanes * np.where(rune_dashes, 1.0, 0.45)
        + 0.54 * violet_lanes * (0.65 + 0.35 * wave_y),
        0.0,
        0.92,
    ).astype(np.float32)
    tile_em = np.where(in_gold_edge | in_mithril_edge, 0.0, tile_em)

    for cy_c in (64.0, 192.0, 320.0, 448.0):
        dy_wrap = ((y_t - cy_c + tile_h * 0.5) % tile_h) - tile_h * 0.5
        arm_y = dy_wrap + dx_c * 0.46 - 28.0
        chev_core = (dx_c < 235.0) & (np.abs(arm_y) < 12.5)
        chev_halo = (dx_c < 252.0) & (np.abs(arm_y) >= 12.5) & (np.abs(arm_y) < 22.0)
        tile_bc = np.where(chev_halo[:, :, None], np.array([0.16, 1.00, 0.80], dtype=np.float32)[None, None, :], tile_bc)
        tile_bc = np.where(chev_core[:, :, None], np.array([1.00, 0.97, 0.86], dtype=np.float32)[None, None, :], tile_bc)
        tile_em = np.where(chev_halo, np.maximum(tile_em, 0.82), tile_em)
        tile_em = np.where(chev_core, 1.0, tile_em)

    bc_out[:, 1024:, :3] = np.tile(tile_bc, (4, 1, 1))
    n_out[:, 1024:, :] = np.tile(tile_n, (4, 1, 1))
    mreo_out[:, 1024:, 0] = np.tile(tile_m, (4, 1))
    mreo_out[:, 1024:, 1] = np.tile(tile_r, (4, 1))
    mreo_out[:, 1024:, 2] = np.tile(tile_em, (4, 1))
    mreo_out[:, 1024:, 3] = np.tile(tile_ao, (4, 1))
    # Selective MM_ConveyorBelt paint masks: rails=Primary (96/255), straps=Secondary (0), light/emissives=Unpainted (255)
    bc_out[:, :768, 3] = 96.0 / 255.0
    bc_out[:, 768:1024, 3] = 0.0
    bc_out[:, 1024:, 3] = 1.0
    bc_out[..., 3] = np.where(mreo_out[..., 2] > 0.05, 1.0, bc_out[..., 3])

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    non_emissive = mreo_out[..., 2] <= 0.05
    assert (
        set(np.unique(bc_u8[:, :768, 3][non_emissive[:, :768]]).tolist()) == {96}
        and set(np.unique(bc_u8[:, 768:1024, 3][non_emissive[:, 768:1024]]).tolist()) == {0}
        and int(bc_u8[..., 3][~non_emissive].min()) == 255
        and int(bc_u8[:, 1024:, 3].min()) == 255
    ), "Unexpected belt paint mask bands"
    assert float(np.abs(bc_out[0, 1024:, :3] - bc_out[512, 1024:, :3]).max()) < 0.015, "512px V periodicity failed"

    Image.fromarray(bc_u8, "RGBA").save(OUT_DIR / "T_FF_AstralConduitMk6_BC.png", optimize=True)
    Image.fromarray((np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        OUT_DIR / "T_FF_AstralConduitMk6_N.png", optimize=True
    )
    Image.fromarray((np.clip(mreo_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGBA").save(
        OUT_DIR / "T_FF_AstralConduitMk6_MREO.png", optimize=True
    )
    print(
        f"[OK] Generated Mk.6 Astral Light Conduit PBR atlas -> {OUT_DIR} "
        f"(alpha_min={bc_u8[..., 3].min()}, em_max={mreo_out[..., 2].max():.2f})"
    )


def main() -> int:
    _generate_astral_conduit_mk6()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
