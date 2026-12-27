#!/usr/bin/env python3
"""
Generate 2048x2048 PBR texture atlases (BaseColor, NormalDX, MREO) for Tier 4 Logistics:
  1. Clockwork Track Belt Atlas -> assets/textures/custom/clockwork_track_belt/T_FF_ClockworkTrackBelt_{BC,N,MREO}.png
     - Left half (U in [0.0, 0.5], stationary):
         U in [0.000, 0.375] (x=0..767):   Blackened wrought-iron & gleaming brass side rails
                                            with riveted Sun-Gold trim strips.
         U in [0.375, 0.500] (x=768..1023): Heavy brass & wrought-iron cross-straps and dome rivets.
     - Right half (U in [0.5, 1.0], scrolling):
         512px vertical period (4 tiles across 2048px, dV = 0.25) articulated brushed Mithril steel
         & brass hinged drive slats with recessed dark grooves, twin gear-tooth guide strips near edges,
         and crisp centered arcane chevron inlays written to MREO Blue channel (B = EmissiveMask).
  2. Aether-Vane Pneumatic Tube Rib Atlas -> assets/textures/custom/pneumatic_tube/T_FF_PneumaticTube_{BC,N,MREO}.png
     - Seamless vertical period along V (0..2047):
         U in [0.00, 0.14] & [0.86, 1.00]: Riveted Sun-Gold & brass compression flange collars with
                                           wrought-iron gasket bevels and 12 evenly spaced dome rivets.
         U in [0.14, 0.86]: Hammered tarnished copper & dark wrought-iron longitudinal cage ribs/straps.

Strict Invariants:
  - Alpha = 255 locked everywhere in BC so FICSIT paint never tints belt/tube hardware orange.
  - DirectX Normal orientation (+Y = green down).
  - MREO channels: R=Metallic, G=Roughness, B=EmissiveMask (Belt chevrons 0.75..1.0 / Tube 0.0), A=AO.

Run:
  .venv/bin/python tools/models/generate_t4_belt_and_tube_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
IRON_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron"
BRASS_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "brass"
GOLD_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "sungold"
STEEL_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "Metal055A"
COPPER_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "Metal047B"

BELT_OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "clockwork_track_belt"
TUBE_OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "pneumatic_tube"

SIZE = 2048


def _load_rgb(path: Path, size: int = SIZE) -> np.ndarray:
    im = Image.open(path).convert("RGB").resize((size, size), Image.Resampling.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


def _blend_normals_dx(base_n: np.ndarray, detail_n: np.ndarray, detail_weight: float = 0.70) -> np.ndarray:
    """Blend two [0..1] DirectX normal maps via partial-derivative blend."""
    b = base_n * 2.0 - 1.0
    d = detail_n * 2.0 - 1.0
    nx = b[..., 0] + d[..., 0] * detail_weight
    ny = b[..., 1] + d[..., 1] * detail_weight
    nz = np.maximum(b[..., 2], 0.20)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def _rotate_ndx_90ccw(n_dx: np.ndarray) -> np.ndarray:
    """Exact 90 deg CCW rotation matching np.rot90(..., k=1) in DirectX tangent space (+Y down)."""
    r = np.rot90(n_dx, k=1)
    return np.stack([r[..., 1], 1.0 - r[..., 0], r[..., 2]], axis=-1)


def _stamp_rivets(
    bc: np.ndarray,
    ndx: np.ndarray,
    ao: np.ndarray,
    rough: np.ndarray,
    metal: np.ndarray | None,
    centers_xy: list[tuple[float, float]],
    radius: float,
    rivet_rgb: tuple[float, float, float] | None = None,
    rivet_metal: float = 0.90,
    rivet_rough: float = 0.28,
    tile_h: int | None = None,
) -> None:
    """Stamp dome rivets with true DirectX normals (+dx, +dy) and periodic V wrapping."""
    h, _w, _ = bc.shape
    period_h = tile_h or h
    yy, xx = np.mgrid[0:h, 0:_w].astype(np.float32)
    for rx, ry in centers_xy:
        dy = ((yy - ry + period_h * 0.5) % period_h) - period_h * 0.5
        dx = xx - rx
        ndx_r = dx / radius
        ndy_r = dy / radius
        r2 = ndx_r * ndx_r + ndy_r * ndy_r
        rmask = r2 < 1.0
        if np.any(rmask):
            nz_r = np.sqrt(np.maximum(0.0, 1.0 - r2[rmask]))
            ndx[rmask, 0] = np.clip(0.5 + 0.48 * ndx_r[rmask], 0.0, 1.0)
            ndx[rmask, 1] = np.clip(0.5 + 0.48 * ndy_r[rmask], 0.0, 1.0)
            ndx[rmask, 2] = np.clip(0.5 + 0.50 * nz_r, 0.0, 1.0)
            shade = 1.25 - 0.35 * r2[rmask]
            if rivet_rgb is not None:
                bc[rmask] = np.clip(np.array(rivet_rgb, dtype=np.float32)[None, :] * shade[:, None], 0.04, 0.95)
            else:
                bc[rmask] = np.clip(bc[rmask] * (1.35 - 0.38 * r2[rmask])[:, None], 0.06, 0.85)
            rough[rmask] = np.clip(rivet_rough + 0.12 * r2[rmask], 0.18, 0.55)
            if metal is not None:
                metal[rmask] = rivet_metal
        ring = (r2 >= 0.94) & (r2 < 1.56)
        if np.any(ring):
            rf = np.clip(1.0 - (np.sqrt(r2[ring]) - 0.97) / 0.28, 0.0, 1.0)
            ao[ring] *= 1.0 - 0.44 * rf
            bc[ring] *= (1.0 - 0.36 * rf)[:, None]


def _generate_clockwork_belt(
    iron_bc: np.ndarray,
    iron_n: np.ndarray,
    iron_orm: np.ndarray,
    brass_bc: np.ndarray,
    brass_n: np.ndarray,
    brass_orm: np.ndarray,
    gold_bc: np.ndarray,
    gold_n: np.ndarray,
    gold_orm: np.ndarray,
    steel_bc: np.ndarray,
    steel_n: np.ndarray,
    steel_orm: np.ndarray,
) -> None:
    BELT_OUT_DIR.mkdir(parents=True, exist_ok=True)

    bc_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    bc_out[..., 3] = 1.0  # Alpha=255 locked everywhere (no FICSIT orange tint)
    n_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    n_out[..., 2] = 1.0
    mreo_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    mreo_out[..., 3] = 1.0

    # 1. Left Rail Channels (x=0..767, U in [0.000, 0.375]):
    #    Blackened wrought iron inner wall + burnished brass outer panel + Sun-Gold top rail lip
    rail_x = np.arange(768, dtype=np.float32)[None, :]
    brass_band = np.clip((rail_x - 165.0) / 24.0, 0.0, 1.0) * np.clip((585.0 - rail_x) / 24.0, 0.0, 1.0)
    gold_lip = np.clip((rail_x - 590.0) / 18.0, 0.0, 1.0) * np.clip((735.0 - rail_x) / 20.0, 0.0, 1.0)

    rail_bc = np.clip(iron_bc[:, :768, :] * 0.78, 0.03, 0.34)
    rail_bc = rail_bc * (1.0 - brass_band[:, :, None]) + brass_bc[:, :768, :] * 0.96 * brass_band[:, :, None]
    rail_bc = rail_bc * (1.0 - gold_lip[:, :, None]) + gold_bc[:, :768, :] * 1.02 * gold_lip[:, :, None]

    rail_n = _blend_normals_dx(iron_n[:, :768, :], brass_n[:, :768, :], 0.65)
    rail_ao = np.clip(iron_orm[:, :768, 0] * (1.0 - 0.5 * brass_band) + brass_orm[:, :768, 0] * 0.5 * brass_band, 0.50, 1.0)
    rail_r = np.clip(
        iron_orm[:, :768, 1] * (1.0 - brass_band - gold_lip)
        + np.clip(brass_orm[:, :768, 1], 0.22, 0.42) * brass_band
        + np.clip(gold_orm[:, :768, 1], 0.18, 0.35) * gold_lip,
        0.18,
        0.64,
    )
    rail_m = np.broadcast_to(np.clip(0.86 + 0.08 * np.maximum(brass_band, gold_lip), 0.82, 0.96), (SIZE, 768)).copy()

    # Longitudinal flange creases at x=180 & x=590 + 512px vertical lap seams
    for cx in (180.0, 590.0):
        dc = np.abs(rail_x - cx)
        cf = np.clip(1.0 - dc / 8.0, 0.0, 1.0)
        cs = 0.5 - 0.5 * np.cos(np.pi * cf)
        rail_bc *= (1.0 - 0.38 * cs)[:, :, None]
        rail_ao *= 1.0 - 0.42 * cs

    y_r = np.arange(SIZE, dtype=np.float32)[:, None]
    lap_ph = (y_r % 512.0) / 512.0
    lap_s = np.where(lap_ph < 0.5, lap_ph, lap_ph - 1.0) * 512.0
    lap_d = np.abs(lap_s)
    lf = np.clip(1.0 - lap_d / 6.0, 0.0, 1.0)
    ls = 0.5 - 0.5 * np.cos(np.pi * lf)
    rail_bc *= (1.0 - 0.42 * ls)[:, :, None]
    rail_ao *= 1.0 - 0.46 * ls

    rail_rivets = [(rx, float(ry)) for ry in range(64, SIZE, 128) for rx in (270.0, 480.0)]
    _stamp_rivets(
        rail_bc,
        rail_n,
        rail_ao,
        rail_r,
        rail_m,
        rail_rivets,
        radius=19.0,
        rivet_rgb=(0.88, 0.66, 0.24),
        rivet_metal=0.94,
        rivet_rough=0.24,
    )
    bc_out[:, :768, :3] = rail_bc
    n_out[:, :768, :] = rail_n
    mreo_out[:, :768, 0] = rail_m
    mreo_out[:, :768, 1] = rail_r
    mreo_out[:, :768, 3] = rail_ao

    # 2. Left Stationary Hardware Strip (x=768..1023, U in [0.375, 0.500]):
    #    Heavy brass & wrought-iron cross-straps and bolster caps
    hw_bc = np.clip(brass_bc[:, :256, :] * 0.88 * 0.65 + iron_bc[:, :256, :] * 0.35, 0.06, 0.68)
    hw_n = _blend_normals_dx(brass_n[:, :256, :], iron_n[:, :256, :], 0.40)
    hw_ao = np.clip(brass_orm[:, :256, 0], 0.52, 1.0)
    hw_r = np.clip(brass_orm[:, :256, 1], 0.24, 0.48)
    hw_m = np.full((SIZE, 256), 0.90, dtype=np.float32)

    hw_rivets = [(rx, float(ry)) for ry in range(128, SIZE, 256) for rx in (72.0, 184.0)]
    _stamp_rivets(
        hw_bc,
        hw_n,
        hw_ao,
        hw_r,
        hw_m,
        hw_rivets,
        radius=23.0,
        rivet_rgb=(0.24, 0.22, 0.20),
        rivet_metal=0.88,
        rivet_rough=0.42,
    )
    bc_out[:, 768:1024, :3] = hw_bc
    n_out[:, 768:1024, :] = hw_n
    mreo_out[:, 768:1024, 0] = hw_m
    mreo_out[:, 768:1024, 1] = hw_r
    mreo_out[:, 768:1024, 3] = hw_ao

    # 3. Right Scrolling Track Half (x=1024..2047, U in [0.500, 1.000]):
    #    512px periodic (4 tiles across 2048px, dV=0.25) articulated steel drive slats,
    #    brass gear-tooth guide strips near edges, and subtle centered chevron runes (B=EmissiveMask)
    tile_h, tile_w = 512, 1024
    rot_st_bc = np.rot90(steel_bc[:tile_w, :tile_h, :], k=1)
    rot_st_n = _rotate_ndx_90ccw(steel_n[:tile_w, :tile_h, :])
    rot_st_orm = np.rot90(steel_orm[:tile_w, :tile_h, :], k=1)
    rot_br_bc = np.rot90(brass_bc[:tile_w, :tile_h, :], k=1)
    rot_br_n = _rotate_ndx_90ccw(brass_n[:tile_w, :tile_h, :])
    rot_br_orm = np.rot90(brass_orm[:tile_w, :tile_h, :], k=1)

    y_t = np.arange(tile_h, dtype=np.float32)[:, None]
    blend_w = 0.5 - 0.5 * np.cos(2.0 * np.pi * y_t / float(tile_h))
    tile_st_bc = rot_st_bc * blend_w[:, :, None] + np.roll(rot_st_bc, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])
    tile_br_bc = rot_br_bc * blend_w[:, :, None] + np.roll(rot_br_bc, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])
    tile_st_n = _blend_normals_dx(rot_st_n, np.roll(rot_st_n, tile_h // 2, axis=0), 0.5)
    tile_br_n = _blend_normals_dx(rot_br_n, np.roll(rot_br_n, tile_h // 2, axis=0), 0.5)
    tile_st_orm = rot_st_orm * blend_w[:, :, None] + np.roll(rot_st_orm, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])
    tile_br_orm = rot_br_orm * blend_w[:, :, None] + np.roll(rot_br_orm, tile_h // 2, axis=0) * (1.0 - blend_w[:, :, None])

    x_loc = np.arange(tile_w, dtype=np.float32)[None, :]
    # Steel articulated slat center + twin brass gear-tooth guide strips near edges (x=0..96 and 928..1024)
    in_brass_edge = (x_loc < 92.0) | (x_loc >= 932.0)
    wear_lane = np.exp(-((x_loc - 315.0) / 140.0) ** 2) + np.exp(-((x_loc - 709.0) / 140.0) ** 2)
    tile_bc = np.where(
        in_brass_edge[:, :, None],
        np.clip(tile_br_bc * 0.98, 0.14, 0.78),
        np.clip(tile_st_bc * (0.48 + 0.36 * wear_lane[:, :, None]), 0.12, 0.62),
    )
    tile_n = np.where(in_brass_edge[:, :, None], tile_br_n, tile_st_n)
    tile_ao = np.where(in_brass_edge, np.clip(tile_br_orm[..., 0], 0.58, 1.0), np.clip(tile_st_orm[..., 0], 0.52, 1.0))
    tile_r = np.where(
        in_brass_edge,
        np.clip(0.24 + (tile_br_orm[..., 1] - 0.4) * 0.18, 0.18, 0.42),
        np.clip(0.38 - 0.14 * wear_lane + (tile_st_orm[..., 1] - 0.5) * 0.18, 0.20, 0.56),
    )
    tile_m = np.broadcast_to(np.where(in_brass_edge, 0.92, 0.90), (tile_h, tile_w)).astype(np.float32).copy()
    tile_em = np.zeros((tile_h, tile_w), dtype=np.float32)

    # 8 articulated slat grooves per 512px period (64px pitch)
    n_slats = 8
    slat_px = tile_h / float(n_slats)
    s_ph = (y_t / float(tile_h)) * n_slats
    s_frac = s_ph - np.floor(s_ph)
    s_sig = np.where(s_frac < 0.5, s_frac, s_frac - 1.0)
    s_dist = np.abs(s_sig) * slat_px
    gf = np.clip(1.0 - s_dist / 5.0, 0.0, 1.0)
    gs = 0.5 - 0.5 * np.cos(np.pi * gf)

    slat_idx = np.floor(s_ph).astype(np.int32) % n_slats
    slat_tones = np.array([1.05, 0.94, 1.04, 0.95, 1.06, 0.93, 1.04, 0.96], dtype=np.float32)
    tile_bc = np.clip(tile_bc * slat_tones[slat_idx][:, :, None], 0.04, 0.80)
    tile_bc *= (1.0 - 0.46 * gs)[:, :, None]
    tile_ao *= 1.0 - 0.50 * gs
    tile_r = np.clip(tile_r + 0.16 * gs, 0.18, 0.72)

    bevel_s = np.where((s_dist > 0.25) & (s_dist < 5.0), np.sin(np.pi * gf), 0.0)
    bevel_ny = np.where(s_sig >= 0.0, -0.72, 0.72) * bevel_s
    bevel_nz = np.sqrt(np.maximum(0.25, 1.0 - bevel_ny * bevel_ny))
    slat_n = np.broadcast_to(
        np.stack([np.full_like(bevel_ny, 0.5), np.clip(bevel_ny * 0.5 + 0.5, 0.0, 1.0), np.clip(bevel_nz * 0.5 + 0.5, 0.0, 1.0)], axis=-1),
        (tile_h, tile_w, 3),
    ).copy()
    tile_n = _blend_normals_dx(tile_n, slat_n, 0.85)

    # Brass gear-tooth pockets every 64px along outer guide tracks (x<76 and x>=948)
    tooth_mask = ((x_loc < 76.0) | (x_loc >= 948.0)) & (np.abs(s_frac - 0.5) < 0.22)
    tile_bc = np.where(tooth_mask[:, :, None], np.clip(tile_bc * 0.52, 0.03, 0.35), tile_bc)
    tile_ao = np.where(tooth_mask, tile_ao * 0.62, tile_ao)

    # Centered glowing arcane chevron inlays (2 chevrons per 512px tile, pointed along -V = +X travel direction)
    # In image coords (y=0 top -> V=1, y=511 bottom -> V=0.75), apex at larger y_t points forward along +X.
    dx_c = np.abs(x_loc - 512.0)
    for cy_c in (128.0, 384.0):
        dy_wrap = ((y_t - cy_c + tile_h * 0.5) % tile_h) - tile_h * 0.5
        arm_y = dy_wrap + dx_c * 0.42 - 24.0
        chev = (dx_c < 145.0) & (np.abs(arm_y) < 9.5)
        edge_trim = (dx_c < 158.0) & (np.abs(arm_y) >= 9.5) & (np.abs(arm_y) < 16.0)
        tile_bc = np.where(edge_trim[:, :, None], np.clip(gold_bc[:tile_h, :tile_w, :] * 0.92, 0.18, 0.85), tile_bc)
        tile_bc = np.where(chev[:, :, None], np.array([0.82, 0.72, 0.38], dtype=np.float32)[None, None, :], tile_bc)
        tile_em = np.where(chev, 0.88, tile_em)
        tile_r = np.where(chev, 0.20, tile_r)

    # Edge guide collar rivets
    collar_rivets = [(rx, float(ry)) for ry in (32, 160, 288, 416) for rx in (116.0, 908.0)]
    _stamp_rivets(
        tile_bc,
        tile_n,
        tile_ao,
        tile_r,
        tile_m,
        collar_rivets,
        radius=10.5,
        rivet_rgb=(0.86, 0.64, 0.22),
        rivet_metal=0.92,
        rivet_rough=0.24,
        tile_h=tile_h,
    )

    bc_out[:, 1024:, :3] = np.tile(tile_bc, (4, 1, 1))
    n_out[:, 1024:, :] = np.tile(tile_n, (4, 1, 1))
    mreo_out[:, 1024:, 0] = np.tile(tile_m, (4, 1))
    mreo_out[:, 1024:, 1] = np.tile(tile_r, (4, 1))
    mreo_out[:, 1024:, 2] = np.tile(tile_em, (4, 1))
    mreo_out[:, 1024:, 3] = np.tile(tile_ao, (4, 1))
    # Selective MM_ConveyorBelt paint masks: rails=Primary (96/255), straps=Secondary (0), track/emissives=Unpainted (255)
    bc_out[:, :768, 3] = 96.0 / 255.0
    bc_out[:, 768:1024, 3] = 0.0
    bc_out[:, 1024:, 3] = 1.0
    bc_out[..., 3] = np.where(mreo_out[..., 2] > 0.05, 1.0, bc_out[..., 3])

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    assert int(bc_u8[:, :768, 3].mean()) == 96 and int(bc_u8[:, 768:1024, 3].max()) == 0 and int(bc_u8[:, 1024:, 3].min()) == 255, "Unexpected belt paint mask bands"
    assert float(np.abs(bc_out[0, 1024:, :3] - bc_out[512, 1024:, :3]).max()) < 0.015, "512px V tile periodicity check failed"

    Image.fromarray(bc_u8, "RGBA").save(BELT_OUT_DIR / "T_FF_ClockworkTrackBelt_BC.png", optimize=True)
    Image.fromarray((np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        BELT_OUT_DIR / "T_FF_ClockworkTrackBelt_N.png", optimize=True
    )
    Image.fromarray((np.clip(mreo_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGBA").save(
        BELT_OUT_DIR / "T_FF_ClockworkTrackBelt_MREO.png", optimize=True
    )
    print(f"[OK] Generated Clockwork Track Belt PBR atlas -> {BELT_OUT_DIR} (alpha_min={bc_u8[..., 3].min()}, em_max={mreo_out[..., 2].max():.2f})")


def _generate_pneumatic_tube_atlas(
    iron_bc: np.ndarray,
    iron_n: np.ndarray,
    iron_orm: np.ndarray,
    brass_bc: np.ndarray,
    brass_n: np.ndarray,
    brass_orm: np.ndarray,
    gold_bc: np.ndarray,
    gold_n: np.ndarray,
    gold_orm: np.ndarray,
    cu_bc: np.ndarray,
    cu_n: np.ndarray,
    cu_orm: np.ndarray,
) -> None:
    TUBE_OUT_DIR.mkdir(parents=True, exist_ok=True)
    u = np.arange(SIZE, dtype=np.float32)[None, :] / float(SIZE)
    yy = np.arange(SIZE, dtype=np.float32)[:, None]

    # Base: hammered tarnished copper & dark wrought-iron structural longitudinal cage ribs
    bc_rgb = np.clip(cu_bc * np.array([1.05, 0.88, 0.70], dtype=np.float32)[None, None, :] * 0.72 + iron_bc * 0.28, 0.05, 0.72)
    ndx = _blend_normals_dx(cu_n, iron_n, 0.35)
    ao = np.clip(cu_orm[..., 0] * 0.65 + iron_orm[..., 0] * 0.35, 0.52, 1.0)
    rough = np.clip(0.34 + (cu_orm[..., 1] - 0.5) * 0.22, 0.22, 0.50)
    metal = np.full((SIZE, SIZE), 0.88, dtype=np.float32)

    # Dark wrought-iron longitudinal seam straps around V=0/1 & V=0.25/0.5/0.75 (wrapping cleanly across V=0/2048)
    for v_center in (0.0, 0.25, 0.50, 0.75):
        v_ph = ((yy / float(SIZE)) - v_center + 0.5) % 1.0 - 0.5
        v_px = np.abs(v_ph) * float(SIZE)
        strap_w = np.clip(1.0 - v_px / 30.0, 0.0, 1.0)
        strap_s = 0.5 - 0.5 * np.cos(np.pi * strap_w)
        bc_rgb = bc_rgb * (1.0 - strap_s[:, :, None]) + (iron_bc * 0.68) * strap_s[:, :, None]
        rough = rough * (1.0 - strap_s) + np.clip(iron_orm[..., 1] * 0.95, 0.38, 0.58) * strap_s
        ao *= 1.0 - 0.30 * np.clip(1.0 - np.abs(v_px - 28.0) / 10.0, 0.0, 1.0)

    # Compression Flange Collars in U in [0.00, 0.14] and [0.86, 1.00]:
    # Outer Sun-Gold compression trim + inner brass flange band + wrought-iron gasket lip
    flange_mask = (u <= 0.14) | (u >= 0.86)
    gold_trim = ((u >= 0.035) & (u <= 0.075)) | ((u >= 0.925) & (u <= 0.965))
    gasket_mask = (u <= 0.025) | (u >= 0.975)

    flange_bc = np.clip(brass_bc * 1.04, 0.18, 0.88)
    bc_rgb = np.where(flange_mask[:, :, None], flange_bc, bc_rgb)
    bc_rgb = np.where(gold_trim[:, :, None], np.clip(gold_bc * 1.05, 0.24, 0.94), bc_rgb)
    bc_rgb = np.where(gasket_mask[:, :, None], np.clip(iron_bc * 0.68, 0.03, 0.28), bc_rgb)

    ndx = np.where(flange_mask[:, :, None], brass_n, ndx)
    ndx = np.where(gold_trim[:, :, None], gold_n, ndx)
    ndx = np.where(gasket_mask[:, :, None], iron_n, ndx)

    rough = np.where(flange_mask, np.clip(0.24 + (brass_orm[..., 1] - 0.4) * 0.16, 0.18, 0.36), rough)
    rough = np.where(gold_trim, np.clip(0.20 + (gold_orm[..., 1] - 0.4) * 0.14, 0.16, 0.32), rough)
    rough = np.where(gasket_mask, 0.48, rough)
    metal = np.where(flange_mask, 0.93, metal)

    # Crisp flange shoulder groove at U=0.14 and U=0.86
    d_step = np.minimum(np.abs(u - 0.14), np.abs(u - 0.86)) * float(SIZE)
    sf = np.clip(1.0 - d_step / 14.0, 0.0, 1.0)
    ss = 0.5 - 0.5 * np.cos(np.pi * sf)
    bc_rgb *= (1.0 - 0.44 * ss)[:, :, None]
    ao *= 1.0 - 0.50 * ss

    # 12 evenly spaced forged iron rivets on both collar bands (V-periodic)
    rivet_centers = []
    for k in range(12):
        ry = (k + 0.5) * (SIZE / 12.0)
        rivet_centers.append((0.105 * SIZE, ry))
        rivet_centers.append((0.895 * SIZE, ry))
    _stamp_rivets(
        bc_rgb,
        ndx,
        ao,
        rough,
        metal,
        rivet_centers,
        radius=20.0,
        rivet_rgb=(0.24, 0.21, 0.18),
        rivet_metal=0.88,
        rivet_rough=0.44,
    )

    bc_rgba = np.ones((SIZE, SIZE, 4), dtype=np.float32)
    bc_rgba[..., :3] = np.clip(bc_rgb, 0.0, 1.0)
    # Selective MM_FactoryBaked paint masks: cage ribs U in [0.14, 0.86] = Primary (96/255), flanges = Secondary (0)
    bc_rgba[..., 3] = np.where((u >= 0.14) & (u <= 0.86), 96.0 / 255.0, 0.0)
    bc_u8 = (bc_rgba * 255.0).round().astype(np.uint8)
    assert int(bc_u8[..., 3].min()) == 0 and int(bc_u8[..., 3].max()) == 96, "Unexpected pneumatic tube alpha mask"

    v_edge_diff = float(np.abs(bc_rgba[0, :, :3] - bc_rgba[-1, :, :3]).mean())
    assert v_edge_diff < 0.015, f"Pneumatic tube atlas V seam too large: {v_edge_diff:.4f}"

    mreo = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    mreo[..., 0] = np.clip(metal, 0.0, 1.0)
    mreo[..., 1] = np.clip(rough, 0.0, 1.0)
    mreo[..., 2] = 0.0
    mreo[..., 3] = np.clip(ao, 0.0, 1.0)

    Image.fromarray(bc_u8, "RGBA").save(TUBE_OUT_DIR / "T_FF_PneumaticTube_BC.png", optimize=True)
    Image.fromarray((np.clip(ndx, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        TUBE_OUT_DIR / "T_FF_PneumaticTube_N.png", optimize=True
    )
    Image.fromarray((mreo * 255.0).round().astype(np.uint8), "RGBA").save(
        TUBE_OUT_DIR / "T_FF_PneumaticTube_MREO.png", optimize=True
    )
    print(f"[OK] Generated Pneumatic Tube PBR atlas -> {TUBE_OUT_DIR} (v_edge_diff={v_edge_diff:.5f}, rough={rough.min():.2f}..{rough.max():.2f})")


def main() -> int:
    iron_bc = _load_rgb(IRON_DIR / "T_FF_WroughtIron_BaseColor.png")
    iron_n = _load_rgb(IRON_DIR / "T_FF_WroughtIron_NormalDX.png")
    iron_orm = _load_rgb(IRON_DIR / "T_FF_WroughtIron_ORM.png")

    brass_bc = _load_rgb(BRASS_DIR / "T_FF_Brass_BaseColor.png")
    brass_n = _load_rgb(BRASS_DIR / "T_FF_Brass_NormalDX.png")
    brass_orm = _load_rgb(BRASS_DIR / "T_FF_Brass_ORM.png")

    gold_bc = _load_rgb(GOLD_DIR / "T_FF_SunGold_BaseColor.png")
    gold_n = _load_rgb(GOLD_DIR / "T_FF_SunGold_NormalDX.png")
    gold_orm = _load_rgb(GOLD_DIR / "T_FF_SunGold_ORM.png")

    steel_bc = _load_rgb(STEEL_DIR / "T_Metal055A_BaseColor.png")
    steel_n = _load_rgb(STEEL_DIR / "T_Metal055A_NormalDX.png")
    steel_orm = _load_rgb(STEEL_DIR / "T_Metal055A_ORM.png")

    cu_bc = _load_rgb(COPPER_DIR / "T_Metal047B_BaseColor.png")
    cu_n = _load_rgb(COPPER_DIR / "T_Metal047B_NormalDX.png")
    cu_orm = _load_rgb(COPPER_DIR / "T_Metal047B_ORM.png")

    _generate_clockwork_belt(iron_bc, iron_n, iron_orm, brass_bc, brass_n, brass_orm, gold_bc, gold_n, gold_orm, steel_bc, steel_n, steel_orm)
    _generate_pneumatic_tube_atlas(iron_bc, iron_n, iron_orm, brass_bc, brass_n, brass_orm, gold_bc, gold_n, gold_orm, cu_bc, cu_n, cu_orm)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
