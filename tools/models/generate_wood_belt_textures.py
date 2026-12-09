#!/usr/bin/env python3
"""
Generate a 2048x2048 PBR texture atlas (BaseColor, NormalDX, MREO) for the
Tier 0/1 Mk.1 Wooden Roller Belt matching Satisfactory's MM_ConveyorBelt layout:

  - Left half (U in [0.0, 0.5], stationary):
      U in [0.000, 0.375] (x=0..767):   Warm aged oak timber beams & crossbars
      U in [0.375, 0.500] (x=768..1023): Blackened forged wrought-iron straps & dome rivets
  - Right half (U in [0.5, 1.0], scrolling):
      Periodic 512px (dV = 0.25) cylindrical oak stave rollers with multi-plank grain variety,
      axle grease/wear shading beside forged iron end collars, and crisp stave bevels.

CRITICAL INVARIANTS:
  - U=0.500 exact seam between stationary hardware and scrolling roller drum
  - 512px vertical period (4 tiles across 2048px -> dV = 0.25 per revolution)
  - Alpha=255 locked everywhere in T_FF_WoodRollerBelt_BC.png so FICSIT paint never tints wood.
  - MREO channels: R=Metallic, G=Roughness, B=EmissiveMask(0), A=AO.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
WOOD_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "brown_planks_03"
IRON_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron"
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wood_roller_belt"

SIZE = 2048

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


def _tint_warm_oak(bc: np.ndarray, brightness: float = 1.0, warmth: float = 1.0) -> np.ndarray:
    """Shift weathered grey-brown planks toward rich warm frontier oak."""
    tinted = np.empty_like(bc)
    tinted[..., 0] = np.clip(bc[..., 0] * 1.24 * brightness * warmth + 0.04, 0.0, 1.0)
    tinted[..., 1] = np.clip(bc[..., 1] * 0.98 * brightness + 0.015, 0.0, 1.0)
    tinted[..., 2] = np.clip(bc[..., 2] * 0.68 * brightness / warmth, 0.0, 1.0)
    return tinted


def _blend_normals_dx(base_n: np.ndarray, detail_n: np.ndarray, detail_weight: float = 0.65) -> np.ndarray:
    """Blend two [0..1] DirectX normal maps via partial-derivative blend."""
    b = base_n * 2.0 - 1.0
    d = detail_n * 2.0 - 1.0
    nx = b[..., 0] + d[..., 0] * detail_weight
    ny = b[..., 1] + d[..., 1] * detail_weight
    nz = np.maximum(b[..., 2], 0.15)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def _rotate_ndx_90ccw(n_dx: np.ndarray) -> np.ndarray:
    """Exact 90 deg CCW rotation matching np.rot90(..., k=1) in DirectX tangent space: (nx', ny') = (ny, -nx)."""
    r = np.rot90(n_dx, k=1)
    return np.stack([r[..., 1], 1.0 - r[..., 0], r[..., 2]], axis=-1)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    wood_bc = _load_rgb(WOOD_DIR / "T_brown_planks_03_BaseColor.png")
    wood_n = _load_rgb(WOOD_DIR / "T_brown_planks_03_NormalDX.png")
    wood_orm = _load_rgb(WOOD_DIR / "T_brown_planks_03_ORM.png")

    iron_bc = _load_rgb(IRON_DIR / "T_FF_WroughtIron_BaseColor.png")
    iron_n = _load_rgb(IRON_DIR / "T_FF_WroughtIron_NormalDX.png")
    iron_orm = _load_rgb(IRON_DIR / "T_FF_WroughtIron_ORM.png")

    # Equalize interior oak planks for seam-free side rails & multi-stave roller variety
    rail_plank_w = 192  # 4 planks * 192 = 768 exact width for U in [0.000, 0.375]
    rail_spans = [0, 3, 6, 8]
    bc_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    bc_out[..., 3] = 1.0  # Alpha=255 -> unpainted mask in MM_ConveyorBelt

    n_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    n_out[..., 0] = 0.5
    n_out[..., 1] = 0.5
    n_out[..., 2] = 1.0

    mreo_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    mreo_out[..., 2] = 0.0  # B = EmissiveMask
    mreo_out[..., 3] = 1.0  # A = AO

    # ------------------------------------------------------------------
    # 1. Left-Top-3/4 Strip (x = 0..767): Seam-Free Warm Oak Rail Boards
    # ------------------------------------------------------------------
    for i, sp_idx in enumerate(rail_spans):
        sx0, sx1 = PLANK_SPANS_2K[sp_idx]
        x0 = i * rail_plank_w
        x1 = x0 + rail_plank_w
        s_bc = np.asarray(
            Image.fromarray((wood_bc[:, sx0:sx1, :] * 255.0).astype(np.uint8)).resize(
                (rail_plank_w, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        s_bc = np.clip(s_bc * (0.40 / max(float(s_bc.mean()), 0.16)), 0.0, 1.0)
        s_n = np.asarray(
            Image.fromarray((wood_n[:, sx0:sx1, :] * 255.0).astype(np.uint8)).resize(
                (rail_plank_w, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        s_orm = np.asarray(
            Image.fromarray((wood_orm[:, sx0:sx1, :] * 255.0).astype(np.uint8)).resize(
                (rail_plank_w, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        bc_out[:, x0:x1, :3] = _tint_warm_oak(s_bc, brightness=1.07 + 0.03 * ((i % 2) * 2 - 1))
        n_out[:, x0:x1, :] = s_n
        mreo_out[:, x0:x1, 0] = 0.0
        mreo_out[:, x0:x1, 1] = np.clip(s_orm[..., 1] * 0.90, 0.45, 0.90)
        mreo_out[:, x0:x1, 3] = np.clip(s_orm[..., 0], 0.50, 1.0)

    # Crisp subtle vertical board grooves every 192px inside x=0..767
    xg_rail = np.arange(768, dtype=np.float32)[None, :]
    r_phase = (xg_rail % rail_plank_w) / float(rail_plank_w)
    r_signed = np.where(r_phase < 0.5, r_phase, r_phase - 1.0) * rail_plank_w
    r_dist = np.abs(r_signed)
    rf = np.clip(1.0 - r_dist / 3.0, 0.0, 1.0)
    rsmooth = 0.5 - 0.5 * np.cos(np.pi * rf)
    bc_out[:, :768, :3] *= 1.0 - 0.36 * rsmooth[:, :, None]
    mreo_out[:, :768, 3] *= 1.0 - 0.40 * rsmooth

    # ------------------------------------------------------------------
    # 2. Forged Iron Hardware Strip (x = 768..1023): Blackened Wrought Iron + Rivets
    # ------------------------------------------------------------------
    iron_strip_bc = iron_bc[:, :256, :].copy()
    iron_strip_n = iron_n[:, :256, :].copy()
    iron_strip_ao = iron_orm[:, :256, 0].copy()
    iron_strip_r = np.clip(iron_orm[:, :256, 1], 0.34, 0.72)

    # Subtle forged bevel highlight/shadow along strap vertical edges (x_local=0..10 and 246..255)
    x_strap = np.arange(256, dtype=np.float32)[None, :]
    edge_d = np.minimum(x_strap, 255.0 - x_strap)
    strap_chamfer = np.clip(1.0 - edge_d / 12.0, 0.0, 1.0)
    iron_strip_bc *= 1.0 - 0.24 * strap_chamfer[:, :, None]
    iron_strip_ao *= 1.0 - 0.30 * strap_chamfer

    # Stamp forged dome rivets evenly along Y with correct DirectX normals (+dx, +dy)
    yy, xx = np.mgrid[0:SIZE, 0:256].astype(np.float32)
    for ry in (128.0, 384.0, 640.0, 896.0, 1152.0, 1408.0, 1664.0, 1920.0):
        for rx in (72.0, 184.0):
            dx = (xx - rx) / 24.0
            dy = (yy - ry) / 24.0
            r2 = dx * dx + dy * dy
            mask = r2 < 1.0
            if np.any(mask):
                nz = np.sqrt(np.maximum(0.0, 1.0 - r2[mask]))
                iron_strip_n[mask, 0] = np.clip(0.5 + 0.48 * dx[mask], 0.0, 1.0)
                iron_strip_n[mask, 1] = np.clip(0.5 + 0.48 * dy[mask], 0.0, 1.0)
                iron_strip_n[mask, 2] = np.clip(0.5 + 0.50 * nz, 0.0, 1.0)
                crown = 1.48 - 0.56 * r2[mask]
                iron_strip_bc[mask] = np.clip(iron_strip_bc[mask] * crown[:, None], 0.04, 0.56)
                iron_strip_r[mask] = np.clip(0.28 + 0.14 * r2[mask], 0.26, 0.44)
            ring = (r2 >= 0.94) & (r2 < 1.55)
            if np.any(ring):
                rf = np.clip(1.0 - (np.sqrt(r2[ring]) - 0.97) / 0.28, 0.0, 1.0)
                iron_strip_ao[ring] *= 1.0 - 0.38 * rf
                iron_strip_bc[ring] *= (1.0 - 0.34 * rf)[:, None]

    bc_out[:, 768:1024, :3] = iron_strip_bc
    n_out[:, 768:1024, :] = iron_strip_n
    mreo_out[:, 768:1024, 0] = iron_orm[:, :256, 2]
    mreo_out[:, 768:1024, 1] = iron_strip_r
    mreo_out[:, 768:1024, 3] = iron_strip_ao

    # ------------------------------------------------------------------
    # 3. Right Half (x = 1024..2047): 100%-Opaque Seamless 512px Periodic
    #    Turned-Oak Roller Drum Texture (tiled 4x vertically -> dV = 0.25)
    # ------------------------------------------------------------------
    tile_h = 512
    tile_w = 1024
    fade_h = 48
    strip_h = 176  # 4 * (176 - 48) = 512 exact vertical cycle
    stride_h = strip_h - fade_h

    tile_bc = np.zeros((tile_h, tile_w, 3), dtype=np.float32)
    tile_n_vec = np.zeros((tile_h, tile_w, 3), dtype=np.float32)
    tile_orm = np.zeros((tile_h, tile_w, 3), dtype=np.float32)
    tile_w_acc = np.zeros((tile_h, 1, 1), dtype=np.float32)

    w_1d = np.ones((strip_h,), dtype=np.float32)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, fade_h, dtype=np.float32))
    w_1d[:fade_h] = ramp
    w_1d[-fade_h:] = ramp[::-1]

    # Sample 4 DISTINCT planks rotated 90 deg CCW so roller stave strips have authentic wood grain variation
    roller_spans = [1, 4, 6, 8]
    for s, sp_idx in enumerate(roller_spans):
        sx0, sx1 = PLANK_SPANS_2K[sp_idx]
        p_bc = np.asarray(
            Image.fromarray((wood_bc[:, sx0:sx1, :] * 255.0).astype(np.uint8)).resize(
                (224, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        p_bc = _tint_warm_oak(np.clip(p_bc * (0.40 / max(float(p_bc.mean()), 0.16)), 0.0, 1.0), brightness=1.10)
        p_n = np.asarray(
            Image.fromarray((wood_n[:, sx0:sx1, :] * 255.0).astype(np.uint8)).resize(
                (224, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        p_orm = np.asarray(
            Image.fromarray((wood_orm[:, sx0:sx1, :] * 255.0).astype(np.uint8)).resize(
                (224, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0

        rot_bc = np.rot90(p_bc, k=1)  # (224, 2048, 3)
        rot_n = _rotate_ndx_90ccw(p_n)
        rot_orm = np.rot90(p_orm, k=1)

        src_x0 = (s * 240) % (rot_bc.shape[1] - tile_w)
        crop_bc = rot_bc[24 : 24 + strip_h, src_x0 : src_x0 + tile_w]
        crop_n = rot_n[24 : 24 + strip_h, src_x0 : src_x0 + tile_w] * 2.0 - 1.0
        crop_orm = rot_orm[24 : 24 + strip_h, src_x0 : src_x0 + tile_w]
        if s % 2 == 1:
            crop_bc = crop_bc[::-1, :, :]
            crop_n = crop_n[::-1, :, :].copy()
            crop_n[..., 1] = -crop_n[..., 1]  # Vertical flip reverses DirectX Y slope sign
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

    # 6 wooden stave bands (~85.33px each) per 512px circumference
    num_staves = 6
    stave_px = tile_h / float(num_staves)
    y_tile = np.arange(tile_h, dtype=np.float32)[:, None]
    stave_phase = (y_tile / float(tile_h)) * num_staves
    stave_idx = np.floor(stave_phase).astype(np.int32) % num_staves
    frac = stave_phase - np.floor(stave_phase)

    stave_tones = np.array([1.04, 0.92, 1.07, 0.95, 1.02, 0.91], dtype=np.float32)
    tile_bc = np.clip(tile_bc * stave_tones[stave_idx][:, :, None], 0.0, 1.0)

    signed_frac = np.where(frac < 0.5, frac, frac - 1.0)
    dist_px = np.abs(signed_frac) * stave_px
    groove_half_w = 2.6
    groove_factor = np.clip(1.0 - dist_px / groove_half_w, 0.0, 1.0)
    groove_smooth = 0.5 - 0.5 * np.cos(np.pi * groove_factor)

    tile_bc *= (1.0 - 0.40 * groove_smooth)[:, :, None]
    tile_ao = np.clip(tile_orm[..., 0] * (1.0 - 0.44 * groove_smooth), 0.35, 1.0)
    tile_m = np.zeros((tile_h, tile_w), dtype=np.float32)
    tile_r = np.clip(tile_orm[..., 1] * 0.90, 0.42, 0.88)

    # DirectX Y-normal on stave groove bevel: below groove (+signed_frac) slopes DOWN into groove -> wait: top of lower stave slopes DOWN-LEFT? Wait:
    # Above groove (signed_frac < 0): height drops going down toward groove -> dh_dy < 0 -> ny_dx = +scale (faces DOWN).
    # Below groove (signed_frac >= 0): height rises going down away from groove -> dh_dy > 0 -> ny_dx = -scale (faces UP).
    bevel_strength = np.where((dist_px > 0.15) & (dist_px < groove_half_w), np.sin(np.pi * groove_factor), 0.0)
    bevel_ny = np.where(signed_frac >= 0.0, -0.65, 0.65) * bevel_strength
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

    # Subtle center cargo-lane polish + axle-grease/wear darkening beside end collars
    x_local = np.arange(tile_w, dtype=np.float32)[None, :]
    wear_l = np.clip((x_local - 184.0) / 36.0, 0.0, 1.0)
    wear_r = np.clip((840.0 - x_local) / 36.0, 0.0, 1.0)
    wear_mask = 0.5 - 0.5 * np.cos(np.pi * np.minimum(wear_l, wear_r))
    tile_bc = np.clip(tile_bc * (1.0 + 0.06 * wear_mask[:, :, None]), 0.0, 1.0)
    tile_r = np.clip(tile_r - 0.09 * wear_mask, 0.34, 0.90)

    grease_l = np.clip(1.0 - (x_local - 44.0) / 28.0, 0.0, 1.0) * (x_local >= 44.0)
    grease_r = np.clip(1.0 - (980.0 - x_local) / 28.0, 0.0, 1.0) * (x_local < 980.0)
    grease = np.maximum(grease_l, grease_r) ** 1.5
    tile_bc *= (1.0 - 0.28 * grease)[:, :, None]
    tile_ao *= 1.0 - 0.22 * grease

    # Forged wrought-iron end collars at x_local < 44 and x_local >= 980
    collar_iron_bc = np.tile(iron_bc[:tile_h, :256, :], (1, 4, 1))
    collar_iron_n = np.tile(iron_n[:tile_h, :256, :], (1, 4, 1))
    collar_iron_r = np.tile(iron_orm[:tile_h, :256, 1], (1, 4))
    collar_iron_m = np.tile(iron_orm[:tile_h, :256, 2], (1, 4))
    collar_iron_ao = np.tile(iron_orm[:tile_h, :256, 0], (1, 4))

    collar_mask = np.zeros((tile_h, tile_w), dtype=bool)
    collar_mask[:, :44] = True
    collar_mask[:, 980:] = True
    tile_bc[collar_mask] = collar_iron_bc[collar_mask]
    tile_n[collar_mask] = collar_iron_n[collar_mask]
    tile_m[collar_mask] = collar_iron_m[collar_mask]
    tile_r[collar_mask] = np.clip(collar_iron_r[collar_mask], 0.32, 0.62)
    tile_ao[collar_mask] = collar_iron_ao[collar_mask]

    seam_mask = np.zeros((tile_h, tile_w), dtype=bool)
    seam_mask[:, 44:50] = True
    seam_mask[:, 974:980] = True
    tile_bc[seam_mask] *= 0.60
    tile_ao[seam_mask] *= 0.60

    # 4 embossed forged dome rivets per collar (DirectX normals: +dx, +dy)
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
                tile_n[rmask, 1] = np.clip(0.5 + 0.48 * dy[rmask], 0.0, 1.0)
                tile_n[rmask, 2] = np.clip(0.5 + 0.50 * nz_r, 0.0, 1.0)
                crown = 1.48 - 0.56 * r2[rmask]
                tile_bc[rmask] = np.clip(tile_bc[rmask] * crown[:, None], 0.04, 0.56)
                tile_r[rmask] = np.clip(0.28 + 0.14 * r2[rmask], 0.26, 0.44)
            ring = (r2 >= 0.94) & (r2 < 1.48)
            if np.any(ring):
                rf = np.clip(1.0 - (np.sqrt(r2[ring]) - 0.97) / 0.24, 0.0, 1.0)
                tile_ao[ring] *= 1.0 - 0.38 * rf
                tile_bc[ring] *= (1.0 - 0.34 * rf)[:, None]

    # Tile the 512x1024 drum tile 4x vertically to fill the 2048x1024 right half
    bc_out[:, 1024:, :3] = np.tile(tile_bc, (4, 1, 1))
    # Selective MM_ConveyorBelt paint masks: rails=Primary (96/255), iron straps=Secondary (0), rollers=Unpainted (255)
    bc_out[:, :768, 3] = 96.0 / 255.0
    bc_out[:, 768:1024, 3] = 0.0
    bc_out[:, 1024:, 3] = 1.0
    n_out[:, 1024:, :] = np.tile(tile_n, (4, 1, 1))
    mreo_out[:, 1024:, 0] = np.tile(tile_m, (4, 1))
    mreo_out[:, 1024:, 1] = np.tile(tile_r, (4, 1))
    mreo_out[:, 1024:, 3] = np.tile(tile_ao, (4, 1))

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    assert int(bc_u8[:, :768, 3].mean()) == 96 and int(bc_u8[:, 768:1024, 3].max()) == 0 and int(bc_u8[:, 1024:, 3].min()) == 255, "Unexpected belt paint mask bands"

    Image.fromarray(bc_u8, "RGBA").save(OUT_DIR / "T_FF_WoodRollerBelt_BC.png", optimize=True)
    Image.fromarray((np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        OUT_DIR / "T_FF_WoodRollerBelt_N.png", optimize=True
    )
    Image.fromarray((np.clip(mreo_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGBA").save(
        OUT_DIR / "T_FF_WoodRollerBelt_MREO.png", optimize=True
    )

    # Matching full 2K seam-free Warm Oak BaseColor (built from our 8 clean equalized planks!)
    full_warm_cols = []
    for i in range(8):
        sx0, sx1 = PLANK_SPANS_2K[(i * 3) % len(PLANK_SPANS_2K)]
        pw = 256
        p_bc = np.asarray(
            Image.fromarray((wood_bc[:, sx0:sx1, :] * 255.0).astype(np.uint8)).resize(
                (pw, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        p_bc = np.roll(np.clip(p_bc * (0.40 / max(float(p_bc.mean()), 0.16)), 0.0, 1.0), i * 317, axis=0)
        full_warm_cols.append(_tint_warm_oak(p_bc, brightness=1.08 + 0.03 * ((i % 2) * 2 - 1)))
    warm_oak_full = np.concatenate(full_warm_cols, axis=1)
    xg_f = np.arange(SIZE, dtype=np.float32)[None, :]
    fp = (xg_f % 256.0) / 256.0
    fs = np.where(fp < 0.5, fp, fp - 1.0) * 256.0
    ff = np.clip(1.0 - np.abs(fs) / 4.0, 0.0, 1.0)
    warm_oak_full *= 1.0 - 0.38 * (0.5 - 0.5 * np.cos(np.pi * ff))[:, :, None]

    Image.fromarray((np.clip(warm_oak_full, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        OUT_DIR / "T_FF_WarmOak_BC.png", optimize=True
    )

    print(f"[OK] Generated 2048x2048 Wooden Roller Belt PBR atlas -> {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
