#!/usr/bin/env python3
"""
Generate a 2048x2048 PBR texture atlas (BaseColor, NormalDX, MREO) for the
Tier 2 Mk.2 Riveted Iron Roller Belt matching Satisfactory's MM_ConveyorBelt layout:

  - Left half (U in [0.0, 0.5], stationary):
      U in [0.000, 0.375] (x=0..767):   Blackened forged wrought-iron side channels
          (x=0..180 inner lip/underside, x=180..590 riveted outer cheek, x=590..767 top flange)
      U in [0.375, 0.500] (x=768..1023): Heavy forged wrought-iron cross-straps & dome rivets
  - Right half (U in [0.5, 1.0], scrolling):
      Periodic 512px (dV = 0.25) turned wrought-iron rollers with brushed steel wear lanes,
      machined traction flutes, bearing-grease shading, and bolted iron end collars.

CRITICAL INVARIANTS:
  - Exact seam at U=0.500 (x=1024) between stationary hardware and scrolling rollers.
  - 512px vertical period (4 tiles across 2048px -> dV = 0.25 per revolution).
  - Alpha=255 locked everywhere in T_FF_IronRollerBelt_BC.png so FICSIT paint never tints.
  - MREO channels: R=Metallic, G=Roughness, B=EmissiveMask(0), A=AO.

Run:
  .venv/bin/python tools/models/generate_iron_belt_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
IRON_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron"
STEEL_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "Metal055A"
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "iron_roller_belt"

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
    """Exact 90 deg CCW rotation matching np.rot90(..., k=1) in DirectX tangent space."""
    r = np.rot90(n_dx, k=1)
    return np.stack([r[..., 1], 1.0 - r[..., 0], r[..., 2]], axis=-1)


def _stamp_rivet_batch(
    bc: np.ndarray,
    ndx: np.ndarray,
    ao: np.ndarray,
    rough: np.ndarray,
    centers_xy: list[tuple[float, float]],
    radius: float,
    tile_h: int | None = None,
) -> None:
    """Stamp forged iron dome rivets with true DirectX normals (+dx, +dy) and AO halos."""
    h, w, _ = bc.shape
    period_h = tile_h or h
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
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
            crown = 1.65 - 0.62 * r2[rmask]
            bc[rmask] = np.clip(bc[rmask] * crown[:, None], 0.08, 0.68)
            rough[rmask] = np.clip(0.24 + 0.14 * r2[rmask], 0.22, 0.42)
        ring = (r2 >= 0.94) & (r2 < 1.56)
        if np.any(ring):
            rf = np.clip(1.0 - (np.sqrt(r2[ring]) - 0.97) / 0.28, 0.0, 1.0)
            ao[ring] *= 1.0 - 0.42 * rf
            bc[ring] *= (1.0 - 0.36 * rf)[:, None]


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    iron_bc = _load_rgb(IRON_DIR / "T_FF_WroughtIron_BaseColor.png")
    iron_n = _load_rgb(IRON_DIR / "T_FF_WroughtIron_NormalDX.png")
    iron_orm = _load_rgb(IRON_DIR / "T_FF_WroughtIron_ORM.png")

    steel_bc = _load_rgb(STEEL_DIR / "T_Metal055A_BaseColor.png")
    steel_n = _load_rgb(STEEL_DIR / "T_Metal055A_NormalDX.png")
    steel_orm = _load_rgb(STEEL_DIR / "T_Metal055A_ORM.png")

    bc_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    bc_out[..., 3] = 1.0  # Alpha=255 -> never accept FICSIT tint paint

    n_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    n_out[..., 0] = 0.5
    n_out[..., 1] = 0.5
    n_out[..., 2] = 1.0

    mreo_out = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    mreo_out[..., 2] = 0.0  # B = EmissiveMask (disabled)
    mreo_out[..., 3] = 1.0  # A = AO

    # ------------------------------------------------------------------
    # 1. Left Rail Channels (x = 0..767, U in [0.000, 0.375]):
    #    Pure hammered dark wrought iron + brushed steel flange wear + rivets
    # ------------------------------------------------------------------
    rail_bc = np.clip(iron_bc[:, :768, :] * 0.86 + steel_bc[:, :768, :] * 0.08, 0.03, 0.42)
    rail_n = _blend_normals_dx(iron_n[:, :768, :], steel_n[:, :768, :], 0.22)
    rail_ao = np.clip(iron_orm[:, :768, 0], 0.45, 1.0)
    rail_r = np.clip(iron_orm[:, :768, 1] * 0.86 + steel_orm[:, :768, 1] * 0.14, 0.28, 0.66)

    # Longitudinal flange creases separating inner lip (x<180), riveted cheek (180..590), top flange (x>590)
    x_r = np.arange(768, dtype=np.float32)[None, :]
    for crease_x in (180.0, 590.0):
        dx_c = x_r - crease_x
        dc = np.abs(dx_c)
        cf = np.clip(1.0 - dc / 8.0, 0.0, 1.0)
        csmooth = 0.5 - 0.5 * np.cos(np.pi * cf)
        rail_bc *= (1.0 - 0.32 * csmooth)[:, :, None]
        rail_ao *= 1.0 - 0.36 * csmooth
        # Bright edge highlight on flange ridge
        ridge = np.clip(1.0 - np.abs(dc - 11.0) / 5.0, 0.0, 1.0)
        rail_bc = np.clip(rail_bc * (1.0 + 0.34 * ridge)[:, :, None], 0.0, 0.55)
        rail_r = np.clip(rail_r - 0.10 * ridge, 0.24, 0.72)

    # Top flange worn steel edge polish on x=620..735
    flange_hi = np.clip(1.0 - np.abs(x_r - 680.0) / 60.0, 0.0, 1.0)
    rail_bc = np.clip(rail_bc * (1.0 + 0.25 * flange_hi)[:, :, None], 0.0, 0.55)
    rail_r = np.clip(rail_r - 0.10 * flange_hi, 0.24, 0.72)

    # Plate lap seams every 512px along Y (modulo 2048) with DX normal bevels
    y_r = np.arange(SIZE, dtype=np.float32)[:, None]
    lap_phase = (y_r % 512.0) / 512.0
    lap_signed = np.where(lap_phase < 0.5, lap_phase, lap_phase - 1.0) * 512.0
    lap_d = np.abs(lap_signed)
    lf = np.clip(1.0 - lap_d / 6.0, 0.0, 1.0)
    lsmooth = 0.5 - 0.5 * np.cos(np.pi * lf)
    rail_bc *= (1.0 - 0.42 * lsmooth)[:, :, None]
    rail_ao *= 1.0 - 0.46 * lsmooth
    bev_lap = np.where((lap_d > 0.25) & (lap_d < 6.0), np.sin(np.pi * lf), 0.0)
    ny_lap = np.where(lap_signed >= 0.0, -0.68, 0.68) * bev_lap
    nz_lap = np.sqrt(np.maximum(0.25, 1.0 - ny_lap * ny_lap))
    lap_n = np.broadcast_to(
        np.stack(
            [np.full_like(ny_lap, 0.5), np.clip(ny_lap * 0.5 + 0.5, 0.0, 1.0), np.clip(nz_lap * 0.5 + 0.5, 0.0, 1.0)],
            axis=-1,
        ),
        (SIZE, 768, 3),
    )
    rail_n = _blend_normals_dx(rail_n, lap_n, 0.75)

    # Two neat staggered rows of forged iron dome rivets inside the outer cheek band (x=285 & x=485)
    rail_rivets: list[tuple[float, float]] = []
    for ry in range(64, SIZE, 128):
        rail_rivets.append((285.0, float(ry)))
        rail_rivets.append((485.0, float(ry)))
    _stamp_rivet_batch(rail_bc, rail_n, rail_ao, rail_r, rail_rivets, radius=19.0)

    bc_out[:, :768, :3] = rail_bc
    n_out[:, :768, :] = rail_n
    mreo_out[:, :768, 0] = np.clip(0.88 + 0.08 * iron_orm[:, :768, 2], 0.82, 0.98)
    mreo_out[:, :768, 1] = rail_r
    mreo_out[:, :768, 3] = rail_ao

    # ------------------------------------------------------------------
    # 2. Left Stationary Hardware Strip (x = 768..1023, U in [0.375, 0.500]):
    #    Heavy bolted brackets, axle caps, and structural crossbars
    # ------------------------------------------------------------------
    hw_bc = np.clip(iron_bc[:, :256, :] * 0.88, 0.04, 0.44)
    hw_n = iron_n[:, :256, :].copy()
    hw_ao = iron_orm[:, :256, 0].copy()
    hw_r = np.clip(iron_orm[:, :256, 1], 0.30, 0.64)

    x_hw = np.arange(256, dtype=np.float32)[None, :]
    edge_d = np.minimum(x_hw, 255.0 - x_hw)
    cham = np.clip(1.0 - edge_d / 12.0, 0.0, 1.0)
    hw_bc *= (1.0 - 0.24 * cham)[:, :, None]
    hw_ao *= 1.0 - 0.30 * cham

    hw_rivets = [(rx, float(ry)) for ry in range(128, SIZE, 256) for rx in (72.0, 184.0)]
    _stamp_rivet_batch(hw_bc, hw_n, hw_ao, hw_r, hw_rivets, radius=24.0)

    bc_out[:, 768:1024, :3] = hw_bc
    n_out[:, 768:1024, :] = hw_n
    mreo_out[:, 768:1024, 0] = np.clip(0.88 + 0.08 * iron_orm[:, :256, 2], 0.84, 0.98)
    mreo_out[:, 768:1024, 1] = hw_r
    mreo_out[:, 768:1024, 3] = hw_ao

    # ------------------------------------------------------------------
    # 3. Right Scrolling Half (x = 1024..2047, U in [0.500, 1.000]):
    #    Seamless 512px (dV = 0.25) fluted wrought-iron/steel rollers with wear lanes
    # ------------------------------------------------------------------
    tile_h, tile_w = 512, 1024
    # Rotate brushed steel horizontally across roller axis (90 deg CCW -> proper DX normal transform)
    rot_steel_bc = np.rot90(steel_bc[:tile_w, :tile_h, :], k=1)  # shape (512, 1024, 3)
    rot_steel_n = _rotate_ndx_90ccw(steel_n[:tile_w, :tile_h, :])
    rot_steel_orm = np.rot90(steel_orm[:tile_w, :tile_h, :], k=1)

    rot_iron_bc = np.rot90(iron_bc[:tile_w, :tile_h, :], k=1)
    rot_iron_n = _rotate_ndx_90ccw(iron_n[:tile_w, :tile_h, :])
    rot_iron_orm = np.rot90(iron_orm[:tile_w, :tile_h, :], k=1)

    # Tile-safe vertical blend across rows 0..511 so seam at y=0/512 is invisible
    y_t = np.arange(tile_h, dtype=np.float32)[:, None]
    blend_w = 0.5 - 0.5 * np.cos(2.0 * np.pi * y_t / float(tile_h))  # 0 at boundaries, 1 at center
    shifted_steel_bc = np.roll(rot_steel_bc, tile_h // 2, axis=0)
    shifted_iron_bc = np.roll(rot_iron_bc, tile_h // 2, axis=0)
    shifted_steel_n = np.roll(rot_steel_n, tile_h // 2, axis=0)
    shifted_iron_n = np.roll(rot_iron_n, tile_h // 2, axis=0)
    shifted_steel_orm = np.roll(rot_steel_orm, tile_h // 2, axis=0)
    shifted_iron_orm = np.roll(rot_iron_orm, tile_h // 2, axis=0)

    tile_steel_bc = rot_steel_bc * blend_w[:, :, None] + shifted_steel_bc * (1.0 - blend_w[:, :, None])
    tile_iron_bc = rot_iron_bc * blend_w[:, :, None] + shifted_iron_bc * (1.0 - blend_w[:, :, None])
    tile_steel_n = _blend_normals_dx(rot_steel_n, shifted_steel_n, 0.5)
    tile_iron_n = _blend_normals_dx(rot_iron_n, shifted_iron_n, 0.5)
    tile_steel_orm = rot_steel_orm * blend_w[:, :, None] + shifted_steel_orm * (1.0 - blend_w[:, :, None])
    tile_iron_orm = rot_iron_orm * blend_w[:, :, None] + shifted_iron_orm * (1.0 - blend_w[:, :, None])

    # Dark wrought-iron drum base blended with machined silvery-steel cargo-lane wear bands
    x_loc = np.arange(tile_w, dtype=np.float32)[None, :]
    lane_a = np.exp(-((x_loc - 310.0) / 140.0) ** 2)
    lane_b = np.exp(-((x_loc - 714.0) / 140.0) ** 2)
    wear_lane = np.clip(lane_a + lane_b + 0.35 * np.exp(-((x_loc - 512.0) / 220.0) ** 2), 0.0, 1.0)

    tile_bc = np.clip(
        tile_iron_bc * 0.72 * (1.0 - 0.65 * wear_lane[:, :, None])
        + tile_steel_bc * (0.28 + 0.62 * wear_lane[:, :, None]),
        0.05,
        0.58,
    )
    tile_n = _blend_normals_dx(tile_iron_n, tile_steel_n, 0.45)
    tile_ao = np.clip(tile_iron_orm[..., 0] * 0.6 + tile_steel_orm[..., 0] * 0.4, 0.50, 1.0)
    tile_r = np.clip(0.48 - 0.18 * wear_lane + (tile_steel_orm[..., 1] - 0.5) * 0.20, 0.22, 0.66)
    tile_m = np.broadcast_to(np.clip(0.88 + 0.08 * wear_lane, 0.85, 0.98), (tile_h, tile_w)).copy()

    # 8 machined transverse traction flutes across 512px circumference (64px pitch -> strong motion read)
    num_flutes = 8
    flute_px = tile_h / float(num_flutes)
    f_phase = (y_t / float(tile_h)) * num_flutes
    f_signed = np.where(f_phase - np.floor(f_phase) < 0.5, f_phase - np.floor(f_phase), f_phase - np.floor(f_phase) - 1.0)
    f_dist = np.abs(f_signed) * flute_px
    groove_hw = 4.5
    gf = np.clip(1.0 - f_dist / groove_hw, 0.0, 1.0)
    gsmooth = 0.5 - 0.5 * np.cos(np.pi * gf)

    # Subtle alternating bar brightness so roller rotation stands out visually
    bar_idx = np.floor(f_phase).astype(np.int32) % num_flutes
    bar_tones = np.array([1.05, 0.93, 1.04, 0.94, 1.06, 0.92, 1.03, 0.95], dtype=np.float32)
    tile_bc = np.clip(tile_bc * bar_tones[bar_idx][:, :, None], 0.0, 0.68)
    tile_bc *= (1.0 - 0.44 * gsmooth)[:, :, None]
    tile_ao *= 1.0 - 0.48 * gsmooth
    tile_r = np.clip(tile_r + 0.14 * gsmooth, 0.22, 0.74)

    bevel_s = np.where((f_dist > 0.25) & (f_dist < groove_hw), np.sin(np.pi * gf), 0.0)
    bevel_ny = np.where(f_signed >= 0.0, -0.72, 0.72) * bevel_s
    bevel_nz = np.sqrt(np.maximum(0.25, 1.0 - bevel_ny * bevel_ny))
    flute_n = np.broadcast_to(
        np.stack(
            [np.full_like(bevel_ny, 0.5), np.clip(bevel_ny * 0.5 + 0.5, 0.0, 1.0), np.clip(bevel_nz * 0.5 + 0.5, 0.0, 1.0)],
            axis=-1,
        ),
        (tile_h, tile_w, 3),
    ).copy()
    tile_n = _blend_normals_dx(tile_n, flute_n, 0.85)

    # Bearing-grease & scale darkening beside forged end collars (x=48..88 and 936..976)
    grease_l = np.clip(1.0 - (x_loc - 48.0) / 36.0, 0.0, 1.0) * (x_loc >= 48.0)
    grease_r = np.clip(1.0 - (976.0 - x_loc) / 36.0, 0.0, 1.0) * (x_loc < 976.0)
    grease = np.maximum(grease_l, grease_r) ** 1.4
    tile_bc *= (1.0 - 0.36 * grease)[:, :, None]
    tile_ao *= 1.0 - 0.28 * grease
    tile_r = np.clip(tile_r - 0.06 * grease, 0.20, 0.75)

    # Forged bolted wrought-iron end collars at x_local < 48 and x_local >= 976
    col_iron_bc = np.tile(iron_bc[:tile_h, :256, :], (1, 4, 1))
    col_iron_n = np.tile(iron_n[:tile_h, :256, :], (1, 4, 1))
    col_iron_r = np.tile(iron_orm[:tile_h, :256, 1], (1, 4))
    col_iron_ao = np.tile(iron_orm[:tile_h, :256, 0], (1, 4))

    col_mask = np.zeros((tile_h, tile_w), dtype=bool)
    col_mask[:, :48] = True
    col_mask[:, 976:] = True
    tile_bc[col_mask] = np.clip(col_iron_bc[col_mask] * 0.85, 0.04, 0.40)
    tile_n[col_mask] = col_iron_n[col_mask]
    tile_m[col_mask] = 0.92
    tile_r[col_mask] = np.clip(col_iron_r[col_mask], 0.32, 0.60)
    tile_ao[col_mask] = col_iron_ao[col_mask]

    seam_mask = np.zeros((tile_h, tile_w), dtype=bool)
    seam_mask[:, 48:54] = True
    seam_mask[:, 970:976] = True
    tile_bc[seam_mask] *= 0.56
    tile_ao[seam_mask] *= 0.56

    collar_rivets = [(rx, float(ry)) for ry in (64, 192, 320, 448) for rx in (24.0, 1000.0)]
    _stamp_rivet_batch(tile_bc, tile_n, tile_ao, tile_r, collar_rivets, radius=11.0, tile_h=tile_h)

    # Tile 4x vertically across right half
    bc_out[:, 1024:, :3] = np.tile(tile_bc, (4, 1, 1))
    # Selective MM_ConveyorBelt paint masks: rails=Primary (96/255), straps=Secondary (0), rollers=Unpainted (255)
    bc_out[:, :768, 3] = 96.0 / 255.0
    bc_out[:, 768:1024, 3] = 0.0
    bc_out[:, 1024:, 3] = 1.0
    n_out[:, 1024:, :] = np.tile(tile_n, (4, 1, 1))
    mreo_out[:, 1024:, 0] = np.tile(tile_m, (4, 1))
    mreo_out[:, 1024:, 1] = np.tile(tile_r, (4, 1))
    mreo_out[:, 1024:, 3] = np.tile(tile_ao, (4, 1))

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    assert int(bc_u8[:, :768, 3].mean()) == 96 and int(bc_u8[:, 768:1024, 3].max()) == 0 and int(bc_u8[:, 1024:, 3].min()) == 255, "Unexpected belt paint mask bands"

    Image.fromarray(bc_u8, "RGBA").save(OUT_DIR / "T_FF_IronRollerBelt_BC.png", optimize=True)
    Image.fromarray((np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        OUT_DIR / "T_FF_IronRollerBelt_N.png", optimize=True
    )
    Image.fromarray((np.clip(mreo_out, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGBA").save(
        OUT_DIR / "T_FF_IronRollerBelt_MREO.png", optimize=True
    )

    print(f"[OK] Generated 2048x2048 Riveted Iron Belt PBR atlas -> {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
