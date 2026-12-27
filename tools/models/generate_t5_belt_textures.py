#!/usr/bin/env python3
"""
Generate 2048x2048 PBR texture atlases (BaseColor, NormalDX, MREO) for Tier 5 Mk.4 Runed Mithril Belt:
  -> assets/textures/custom/runed_belt_mk4/T_FF_RunedBeltMk4_{BC,N,MREO}.png

UV Layout (exact U=0.500 atlas split matching MM_ConveyorBelt):
  - Left half (U in [0.0, 0.5], stationary):
      U in [0.000, 0.375] (x=0..767):   Polished Mithril-Steel side rails with recessed dark basalt
                                         inner channel and burnished Sun-Gold beveled rail lip + rivets.
      U in [0.375, 0.500] (x=768..1023): Mithril & Sun-Gold riveted bolster straps & axles.
  - Right half (U in [0.5, 1.0], scrolling):
      512px vertical period (4 tiles across 2048px, dV = 0.25) brushed Mithril-Slate articulated
      plates with Sun-Gold outer tooth tracks and crisp glowing Arcane Cyan runic chevrons
      written to MREO Blue channel (B = EmissiveMask).

Strict Invariants:
  - Alpha = 255 locked everywhere in BC so FICSIT paint never tints belt hardware orange.
  - DirectX Normal orientation (+Y = green down).
  - MREO channels: R=Metallic, G=Roughness, B=EmissiveMask, A=AO.

Run:
  .venv/bin/python tools/models/generate_t5_belt_textures.py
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
BRASS_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "brass"
STEEL_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "Metal055A"
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "runed_belt_mk4"

SIZE = 2048


def _generate_runed_belt_mk4() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    basalt_bc = t4_tex._load_rgb(BASALT_DIR / "T_FF_DarkBasalt_BaseColor.png")
    basalt_n = t4_tex._load_rgb(BASALT_DIR / "T_FF_DarkBasalt_NormalDX.png")
    basalt_orm = t4_tex._load_rgb(BASALT_DIR / "T_FF_DarkBasalt_ORM.png")

    gold_bc = t4_tex._load_rgb(GOLD_DIR / "T_FF_SunGold_BaseColor.png")
    gold_n = t4_tex._load_rgb(GOLD_DIR / "T_FF_SunGold_NormalDX.png")
    gold_orm = t4_tex._load_rgb(GOLD_DIR / "T_FF_SunGold_ORM.png")

    brass_bc = t4_tex._load_rgb(BRASS_DIR / "T_FF_Brass_BaseColor.png")
    brass_n = t4_tex._load_rgb(BRASS_DIR / "T_FF_Brass_NormalDX.png")
    brass_orm = t4_tex._load_rgb(BRASS_DIR / "T_FF_Brass_ORM.png")

    steel_bc = t4_tex._load_rgb(STEEL_DIR / "T_Metal055A_BaseColor.png")
    steel_n = t4_tex._load_rgb(STEEL_DIR / "T_Metal055A_NormalDX.png")
    steel_orm = t4_tex._load_rgb(STEEL_DIR / "T_Metal055A_ORM.png")

    bc_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    bc_out[..., 3] = 1.0  # Alpha=255 locked everywhere (prevents FICSIT orange tint)
    n_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    n_out[..., 2] = 1.0
    mreo_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    mreo_out[..., 3] = 1.0

    # 1. Stationary Side Rails (x=0..767, U in [0.000, 0.375]):
    #    Dark basalt inner wall + silvery Mithril-Steel mid-channel + gleaming Sun-Gold upper rail lip
    rail_x = np.arange(768, dtype=np.float32)[None, :]
    mithril_band = np.clip((rail_x - 155.0) / 22.0, 0.0, 1.0) * np.clip((585.0 - rail_x) / 22.0, 0.0, 1.0)
    gold_lip = np.clip((rail_x - 590.0) / 18.0, 0.0, 1.0) * np.clip((738.0 - rail_x) / 20.0, 0.0, 1.0)

    rail_bc = np.clip(basalt_bc[:, :768, :] * 0.85, 0.04, 0.30)
    rail_bc = rail_bc * (1.0 - mithril_band[:, :, None]) + np.clip(steel_bc[:, :768, :] * 1.10, 0.25, 0.82) * mithril_band[:, :, None]
    rail_bc = rail_bc * (1.0 - gold_lip[:, :, None]) + np.clip(gold_bc[:, :768, :] * 1.05, 0.32, 0.90) * gold_lip[:, :, None]

    rail_n = t4_tex._blend_normals_dx(steel_n[:, :768, :], basalt_n[:, :768, :], 0.45)
    rail_ao = np.clip(basalt_orm[:, :768, 0] * (1.0 - 0.55 * mithril_band) + steel_orm[:, :768, 0] * 0.55 * mithril_band, 0.52, 1.0)
    rail_r = np.clip(
        basalt_orm[:, :768, 1] * (1.0 - mithril_band - gold_lip)
        + np.clip(steel_orm[:, :768, 1], 0.18, 0.38) * mithril_band
        + np.clip(gold_orm[:, :768, 1], 0.16, 0.32) * gold_lip,
        0.16,
        0.66,
    )
    rail_m = np.broadcast_to(np.clip(0.15 + 0.78 * np.maximum(mithril_band, gold_lip), 0.12, 0.96), (SIZE, 768)).copy()

    for cx in (170.0, 588.0):
        dc = np.abs(rail_x - cx)
        cf = np.clip(1.0 - dc / 8.0, 0.0, 1.0)
        cs = 0.5 - 0.5 * np.cos(np.pi * cf)
        rail_bc *= (1.0 - 0.42 * cs)[:, :, None]
        rail_ao *= 1.0 - 0.45 * cs

    y_r = np.arange(SIZE, dtype=np.float32)[:, None]
    lap_ph = (y_r % 512.0) / 512.0
    lap_s = np.where(lap_ph < 0.5, lap_ph, lap_ph - 1.0) * 512.0
    lf = np.clip(1.0 - np.abs(lap_s) / 6.0, 0.0, 1.0)
    ls = 0.5 - 0.5 * np.cos(np.pi * lf)
    rail_bc *= (1.0 - 0.40 * ls)[:, :, None]
    rail_ao *= 1.0 - 0.44 * ls

    # Subtle glowing rune seam line along the upper rail lip (x=665..676)
    rune_rail = (np.abs(rail_x - 670.0) < 6.0) & (np.abs(lap_s) > 40.0)
    rail_em = np.where(rune_rail, 0.55, 0.0).astype(np.float32)
    rail_bc = np.where(rune_rail[:, :, None], np.array([0.28, 0.85, 0.98], dtype=np.float32)[None, None, :], rail_bc)

    rail_rivets = [(rx, float(ry)) for ry in range(64, SIZE, 128) for rx in (275.0, 485.0)]
    t4_tex._stamp_rivets(
        rail_bc,
        rail_n,
        rail_ao,
        rail_r,
        rail_m,
        rail_rivets,
        radius=19.0,
        rivet_rgb=(0.94, 0.74, 0.28),
        rivet_metal=0.95,
        rivet_rough=0.22,
    )
    bc_out[:, :768, :3] = rail_bc
    n_out[:, :768, :] = rail_n
    mreo_out[:, :768, 0] = rail_m
    mreo_out[:, :768, 1] = rail_r
    mreo_out[:, :768, 2] = rail_em
    mreo_out[:, :768, 3] = rail_ao

    # 2. Stationary Hardware Straps (x=768..1023, U in [0.375, 0.500]):
    hw_bc = np.clip(steel_bc[:, :256, :] * 0.75 + gold_bc[:, :256, :] * 0.30, 0.14, 0.84)
    hw_n = t4_tex._blend_normals_dx(steel_n[:, :256, :], gold_n[:, :256, :], 0.35)
    hw_ao = np.clip(steel_orm[:, :256, 0], 0.55, 1.0)
    hw_r = np.clip(steel_orm[:, :256, 1], 0.20, 0.42)
    hw_m = np.full((SIZE, 256), 0.92, dtype=np.float32)
    hw_rivets = [(rx, float(ry)) for ry in range(128, SIZE, 256) for rx in (72.0, 184.0)]
    t4_tex._stamp_rivets(
        hw_bc,
        hw_n,
        hw_ao,
        hw_r,
        hw_m,
        hw_rivets,
        radius=22.0,
        rivet_rgb=(0.92, 0.72, 0.26),
        rivet_metal=0.95,
        rivet_rough=0.22,
    )
    bc_out[:, 768:1024, :3] = hw_bc
    n_out[:, 768:1024, :] = hw_n
    mreo_out[:, 768:1024, 0] = hw_m
    mreo_out[:, 768:1024, 1] = hw_r
    mreo_out[:, 768:1024, 3] = hw_ao

    # 3. Scrolling Runed Mithril Track Belt (x=1024..2047, U in [0.500, 1.000]):
    #    512px periodic (4 tiles across 2048px, dV=0.25)
    tile_h, tile_w = 512, 1024
    rot_st_bc = np.rot90(steel_bc[:tile_w, :tile_h, :], k=1)
    rot_st_n = t4_tex._rotate_ndx_90ccw(steel_n[:tile_w, :tile_h, :])
    rot_st_orm = np.rot90(steel_orm[:tile_w, :tile_h, :], k=1)
    rot_gd_bc = np.rot90(gold_bc[:tile_w, :tile_h, :], k=1)
    rot_gd_n = t4_tex._rotate_ndx_90ccw(gold_n[:tile_w, :tile_h, :])
    rot_gd_orm = np.rot90(gold_orm[:tile_w, :tile_h, :], k=1)
    rot_ba_bc = np.rot90(basalt_bc[:tile_w, :tile_h, :], k=1)

    y_t = np.arange(tile_h, dtype=np.float32)[:, None]
    blend_w = 0.5 - 0.5 * np.cos(2.0 * np.pi * y_t / float(tile_h))
    tile_st_bc = rot_st_bc * blend_w[:, :, None] + np.roll(rot_st_bc, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])
    tile_gd_bc = rot_gd_bc * blend_w[:, :, None] + np.roll(rot_gd_bc, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])
    tile_ba_bc = rot_ba_bc * blend_w[:, :, None] + np.roll(rot_ba_bc, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])
    tile_st_n = t4_tex._blend_normals_dx(rot_st_n, np.roll(rot_st_n, tile_h // 2, axis=0), 0.5)
    tile_gd_n = t4_tex._blend_normals_dx(rot_gd_n, np.roll(rot_gd_n, tile_h // 2, axis=0), 0.5)
    tile_st_orm = rot_st_orm * blend_w[:, :, None] + np.roll(rot_st_orm, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])
    tile_gd_orm = rot_gd_orm * blend_w[:, :, None] + np.roll(rot_gd_orm, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])

    x_loc = np.arange(tile_w, dtype=np.float32)[None, :]
    in_gold_edge = (x_loc < 88.0) | (x_loc >= 936.0)
    in_mithril_trim = ((x_loc >= 88.0) & (x_loc < 176.0)) | ((x_loc >= 848.0) & (x_loc < 936.0))
    wear_lane = np.exp(-((x_loc - 340.0) / 145.0) ** 2) + np.exp(-((x_loc - 684.0) / 145.0) ** 2)

    slate_plate = np.clip(tile_ba_bc * 0.58 + tile_st_bc * 0.38 * (0.65 + 0.35 * wear_lane[:, :, None]), 0.08, 0.44)
    mithril_trim_bc = np.clip(tile_st_bc * 1.12, 0.30, 0.85)
    tile_bc = np.where(in_gold_edge[:, :, None], np.clip(tile_gd_bc * 1.04, 0.28, 0.90), slate_plate)
    tile_bc = np.where(in_mithril_trim[:, :, None], mithril_trim_bc, tile_bc)

    tile_n = np.where(in_gold_edge[:, :, None], tile_gd_n, tile_st_n)
    tile_ao = np.where(in_gold_edge, np.clip(tile_gd_orm[..., 0], 0.60, 1.0), np.clip(tile_st_orm[..., 0], 0.52, 1.0))
    tile_r = np.where(
        in_gold_edge | in_mithril_trim,
        np.clip(0.22 + (tile_gd_orm[..., 1] - 0.4) * 0.16, 0.16, 0.36),
        np.clip(0.42 - 0.14 * wear_lane + (tile_st_orm[..., 1] - 0.5) * 0.16, 0.24, 0.60),
    )
    tile_m = np.broadcast_to(np.where(in_gold_edge | in_mithril_trim, 0.95, 0.55), (tile_h, tile_w)).astype(np.float32).copy()
    tile_em = np.zeros((tile_h, tile_w), dtype=np.float32)

    # 8 articulated runed plate seams per 512px period
    n_slats = 8
    slat_px = tile_h / float(n_slats)
    s_ph = (y_t / float(tile_h)) * n_slats
    s_frac = s_ph - np.floor(s_ph)
    s_sig = np.where(s_frac < 0.5, s_frac, s_frac - 1.0)
    s_dist = np.abs(s_sig) * slat_px
    gf = np.clip(1.0 - s_dist / 5.0, 0.0, 1.0)
    gs = 0.5 - 0.5 * np.cos(np.pi * gf)

    slat_idx = np.floor(s_ph).astype(np.int32) % n_slats
    slat_tones = np.array([1.05, 0.95, 1.04, 0.95, 1.05, 0.94, 1.04, 0.96], dtype=np.float32)
    tile_bc = np.clip(tile_bc * slat_tones[slat_idx][:, :, None], 0.05, 0.88)
    tile_bc *= (1.0 - 0.46 * gs)[:, :, None]
    tile_ao *= 1.0 - 0.50 * gs
    tile_r = np.clip(tile_r + 0.16 * gs, 0.16, 0.72)

    bevel_s = np.where((s_dist > 0.25) & (s_dist < 5.0), np.sin(np.pi * gf), 0.0)
    bevel_ny = np.where(s_sig >= 0.0, -0.72, 0.72) * bevel_s
    bevel_nz = np.sqrt(np.maximum(0.25, 1.0 - bevel_ny * bevel_ny))
    slat_n = np.broadcast_to(
        np.stack([np.full_like(bevel_ny, 0.5), np.clip(bevel_ny * 0.5 + 0.5, 0.0, 1.0), np.clip(bevel_nz * 0.5 + 0.5, 0.0, 1.0)], axis=-1),
        (tile_h, tile_w, 3),
    ).copy()
    tile_n = t4_tex._blend_normals_dx(tile_n, slat_n, 0.85)

    # Outer cog pockets every 64px
    tooth_mask = ((x_loc < 72.0) | (x_loc >= 952.0)) & (np.abs(s_frac - 0.5) < 0.22)
    tile_bc = np.where(tooth_mask[:, :, None], np.clip(tile_bc * 0.50, 0.04, 0.36), tile_bc)
    tile_ao = np.where(tooth_mask, tile_ao * 0.62, tile_ao)

    # Double-Nested Glowing Arcane Cyan + Sun-Gold Runic Chevrons (4 chevrons per 512px tile, pointed forward)
    dx_c = np.abs(x_loc - 512.0)
    for cy_c in (64.0, 192.0, 320.0, 448.0):
        dy_wrap = ((y_t - cy_c + tile_h * 0.5) % tile_h) - tile_h * 0.5
        arm_y = dy_wrap + dx_c * 0.44 - 28.0
        chev = (dx_c < 175.0) & (np.abs(arm_y) < 10.5)
        gold_frame = (dx_c < 192.0) & (np.abs(arm_y) >= 10.5) & (np.abs(arm_y) < 17.5)
        tile_bc = np.where(gold_frame[:, :, None], np.clip(tile_gd_bc * 1.05, 0.30, 0.90), tile_bc)
        tile_bc = np.where(chev[:, :, None], np.array([0.28, 0.88, 1.0], dtype=np.float32)[None, None, :], tile_bc)
        tile_em = np.where(chev, 0.94, tile_em)
        tile_r = np.where(chev, 0.18, tile_r)

    # Subtle glowing rune pips along inner Mithril trim (every 128px)
    for ry in (64.0, 192.0, 320.0, 448.0):
        dy_p = ((y_t - ry + tile_h * 0.5) % tile_h) - tile_h * 0.5
        for px in (132.0, 892.0):
            r_pip = ((x_loc - px) ** 2 + dy_p ** 2) < (14.0 ** 2)
            tile_bc = np.where(r_pip[:, :, None], np.array([0.32, 0.90, 1.0], dtype=np.float32)[None, None, :], tile_bc)
            tile_em = np.where(r_pip, 0.85, tile_em)

    bc_out[:, 1024:, :3] = np.tile(tile_bc, (4, 1, 1))
    n_out[:, 1024:, :] = np.tile(tile_n, (4, 1, 1))
    mreo_out[:, 1024:, 0] = np.tile(tile_m, (4, 1))
    mreo_out[:, 1024:, 1] = np.tile(tile_r, (4, 1))
    mreo_out[:, 1024:, 2] = np.tile(tile_em, (4, 1))
    mreo_out[:, 1024:, 3] = np.tile(tile_ao, (4, 1))
    # Selective MM_ConveyorBelt paint masks: rails=Primary (96/255), bolsters=Secondary (0), rollers/emissives=Unpainted (255)
    bc_out[:, :768, 3] = 96.0 / 255.0
    bc_out[:, 768:1024, 3] = 0.0
    bc_out[:, 1024:, 3] = 1.0
    bc_out[..., 3] = np.where(mreo_out[..., 2] > 0.05, 1.0, bc_out[..., 3])

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    non_em_rail = mreo_out[:, :768, 2] <= 0.05
    assert int(bc_u8[:, :768, 3][non_em_rail].min()) == 96 and int(bc_u8[:, 768:1024, 3].max()) == 0 and int(bc_u8[:, 1024:, 3].min()) == 255, "Unexpected belt paint mask bands"
    assert float(np.abs(bc_out[0, 1024:, :3] - bc_out[512, 1024:, :3]).max()) < 0.015, "512px V tile periodicity check failed"

    Image.fromarray(bc_u8, "RGBA").save(OUT_DIR / "T_FF_RunedBeltMk4_BC.png", optimize=True)
    Image.fromarray((np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        OUT_DIR / "T_FF_RunedBeltMk4_N.png", optimize=True
    )
    Image.fromarray((np.clip(mreo_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGBA").save(
        OUT_DIR / "T_FF_RunedBeltMk4_MREO.png", optimize=True
    )
    print(f"[OK] Generated Mk.4 Runed Mithril Belt PBR atlas -> {OUT_DIR} (alpha_min={bc_u8[..., 3].min()}, em_max={mreo_out[..., 2].max():.2f})")
    return None


def main() -> int:
    _generate_runed_belt_mk4()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
