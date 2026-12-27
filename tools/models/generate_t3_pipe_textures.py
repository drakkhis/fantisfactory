#!/usr/bin/env python3
"""
Generate a 2048x2048 PBR texture atlas (BaseColor, NormalDX, MREO) for the
Tier 3 Tarnished Copper Fluid Pipe (MI_FF_CopperPipe_Mk1):

  - U in [0.00, 0.12] (x=0..245) & U in [0.88, 1.00] (x=1802..2047):
      Gleaming riveted brass flange collars, dark wrought-iron gasket lips at ends,
      crisp inner bevel step grooves, and 12 evenly spaced dome rivets around V.
  - U in [0.12, 0.88] (x=246..1801):
      Hammered warm tarnished copper barrel (based on Metal047B) with subtle
      copper oxidation streaks and a dark wrought-iron longitudinal weld seam +
      staggered seam rivets near V=0 / V=1.

CRITICAL INVARIANTS:
  - Alpha=255 locked everywhere in T_FF_CopperPipe_BC.png so FICSIT paint never
    tints the copper/brass pipe orange.
  - Seamless vertical periodicity along V (Y=0..2047).
  - DirectX Normal orientation (+Y = green down).
  - MREO packing: R=Metallic, G=Roughness, B=EmissiveMask(0), A=AO.

Run:
  .venv/bin/python tools/models/generate_t3_pipe_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
COPPER_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "Metal047B"
BRASS_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "brass"
IRON_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron"
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "copper_pipe"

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


def _stamp_rivets(
    bc: np.ndarray,
    ndx: np.ndarray,
    ao: np.ndarray,
    rough: np.ndarray,
    metal: np.ndarray,
    centers_xy: list[tuple[float, float]],
    radius: float,
    rivet_rgb: tuple[float, float, float],
    rivet_metal: float,
    rivet_rough: float,
) -> None:
    """Stamp dome rivets with true DirectX tangent normals and periodic V wrapping."""
    h, w, _ = bc.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for rx, ry in centers_xy:
        dy = ((yy - ry + h * 0.5) % h) - h * 0.5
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
            shade = 1.15 - 0.35 * r2[rmask]
            bc[rmask] = np.clip(np.array(rivet_rgb, dtype=np.float32)[None, :] * shade[:, None], 0.02, 0.95)
            rough[rmask] = np.clip(rivet_rough + 0.12 * r2[rmask], 0.18, 0.65)
            metal[rmask] = rivet_metal
        ring = (r2 >= 0.94) & (r2 < 1.58)
        if np.any(ring):
            rf = np.clip(1.0 - (np.sqrt(r2[ring]) - 0.97) / 0.28, 0.0, 1.0)
            ao[ring] *= 1.0 - 0.46 * rf
            bc[ring] *= (1.0 - 0.38 * rf)[:, None]


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    cu_bc = _load_rgb(COPPER_DIR / "T_Metal047B_BaseColor.png")
    cu_n = _load_rgb(COPPER_DIR / "T_Metal047B_NormalDX.png")
    cu_orm = _load_rgb(COPPER_DIR / "T_Metal047B_ORM.png")

    br_bc = _load_rgb(BRASS_DIR / "T_FF_Brass_BaseColor.png")
    br_n = _load_rgb(BRASS_DIR / "T_FF_Brass_NormalDX.png")
    br_orm = _load_rgb(BRASS_DIR / "T_FF_Brass_ORM.png")

    ir_bc = _load_rgb(IRON_DIR / "T_FF_WroughtIron_BaseColor.png")
    ir_n = _load_rgb(IRON_DIR / "T_FF_WroughtIron_NormalDX.png")
    ir_orm = _load_rgb(IRON_DIR / "T_FF_WroughtIron_ORM.png")

    xx = np.arange(SIZE, dtype=np.float32)[None, :]
    yy = np.arange(SIZE, dtype=np.float32)[:, None]
    u = xx / float(SIZE)
    v = yy / float(SIZE)

    # 1. Warm hammered tarnished copper base across full canvas
    # Organic overlapping incommensurable hammered dimples + warm bronze-copper mottling
    dimple_a = np.sin(2.0 * np.pi * (u * 13.0 + v * 7.0) + 0.6 * np.sin(2.0 * np.pi * v * 5.0))
    dimple_b = np.sin(2.0 * np.pi * (u * 19.0 - v * 11.0) + 0.5 * np.cos(2.0 * np.pi * u * 9.0))
    dimple_wave = 0.5 * (dimple_a + dimple_b)
    tarnish = 0.5 + 0.5 * np.sin(2.0 * np.pi * v * 3.0 + 1.4 * np.sin(2.0 * np.pi * u * 5.0))
    cu_tinted = np.empty_like(cu_bc)
    cu_tinted[..., 0] = np.clip(cu_bc[..., 0] * 1.12 * (0.92 + 0.14 * tarnish), 0.14, 0.88)
    cu_tinted[..., 1] = np.clip(cu_bc[..., 1] * 0.90 * (0.86 + 0.18 * tarnish), 0.06, 0.55)
    cu_tinted[..., 2] = np.clip(cu_bc[..., 2] * 0.72 * (0.85 + 0.24 * (1.0 - tarnish)), 0.03, 0.34)

    bc_rgb = cu_tinted.copy()
    ndx = cu_n.copy()
    ao = np.clip(cu_orm[..., 0], 0.55, 1.0)
    rough = np.clip(0.36 + (cu_orm[..., 1] - 0.5) * 0.22 + 0.05 * (1.0 - tarnish), 0.22, 0.52)
    metal = np.full((SIZE, SIZE), 0.86, dtype=np.float32)

    # Subtle hand-hammered peen normal relief on copper barrel (no artificial grid)
    du = np.gradient(dimple_wave, axis=1) * 1.8
    dv = np.gradient(dimple_wave, axis=0) * 1.8
    hammer_n = np.stack([
        np.clip(0.5 + du, 0.0, 1.0),
        np.clip(0.5 + dv, 0.0, 1.0),
        np.full_like(du, 0.98),
    ], axis=-1)
    ndx = _blend_normals_dx(ndx, hammer_n, 0.32)

    # 2. Longitudinal dark wrought-iron weld seam near V=0 / V=1 (wrapping cleanly across bottom seam)
    v_dist_px = np.minimum(yy, float(SIZE) - yy)
    weld_w = np.clip(1.0 - v_dist_px / 28.0, 0.0, 1.0)
    weld_smooth = 0.5 - 0.5 * np.cos(np.pi * weld_w)
    weld_mask = np.broadcast_to(weld_smooth > 0.02, (SIZE, SIZE))
    bc_rgb = bc_rgb * (1.0 - weld_smooth[:, :, None]) + (ir_bc * 0.78) * weld_smooth[:, :, None]
    rough = rough * (1.0 - weld_smooth) + np.clip(ir_orm[..., 1] * 0.95, 0.42, 0.62) * weld_smooth
    metal = metal * (1.0 - weld_smooth) + 0.88 * weld_smooth
    ao *= 1.0 - 0.34 * np.clip(1.0 - np.abs(v_dist_px - 26.0) / 10.0, 0.0, 1.0)
    # Weld ridge normal along Y
    y_signed = np.where(yy < SIZE * 0.5, yy, yy - float(SIZE))
    weld_ny = np.where((v_dist_px > 2.0) & (v_dist_px < 28.0), -0.45 * np.sign(y_signed) * weld_smooth, 0.0)
    weld_n = np.broadcast_to(
        np.stack([np.full_like(weld_ny, 0.5), np.clip(0.5 + weld_ny, 0.0, 1.0), np.full_like(weld_ny, 0.92)], axis=-1),
        (SIZE, SIZE, 3),
    ).copy()
    ndx = np.where(weld_mask[:, :, None], _blend_normals_dx(ndx, weld_n, 0.7), ndx)

    # 3. Gleaming riveted brass flange collars in U in [0.00, 0.12] and U in [0.88, 1.00]
    flange_mask = (u <= 0.12) | (u >= 0.88)
    flange_bc = np.clip(br_bc * np.array([1.08, 1.00, 0.78], dtype=np.float32)[None, None, :], 0.15, 0.92)
    bc_rgb = np.where(flange_mask[:, :, None], flange_bc, bc_rgb)
    ndx = np.where(flange_mask[:, :, None], br_n, ndx)
    ao = np.where(flange_mask, np.clip(br_orm[..., 0], 0.65, 1.0), ao)
    rough = np.where(flange_mask, np.clip(0.26 + (br_orm[..., 1] - 0.4) * 0.18, 0.18, 0.38), rough)
    metal = np.where(flange_mask, 0.92, metal)

    # Dark wrought-iron end gasket lips near extreme edges (U in (0.012, 0.028] and [0.972, 0.988))
    gasket_mask = (u <= 0.028) | (u >= 0.972)
    bc_rgb = np.where(gasket_mask[:, :, None], np.clip(ir_bc * 0.72, 0.03, 0.30), bc_rgb)
    ndx = np.where(gasket_mask[:, :, None], ir_n, ndx)
    rough = np.where(gasket_mask, 0.48, rough)
    metal = np.where(gasket_mask, 0.84, metal)
    ao = np.where(gasket_mask, ao * 0.72, ao)

    # Matte-black interior bore void band at extreme U edges (U <= 0.012 and U >= 0.988)
    # Used by the recessed inner bore cap discs on SM_FF_CopperPipe_Mk1 while staying 1-slot spline-safe!
    void_mask = (u <= 0.012) | (u >= 0.988)
    bc_rgb = np.where(void_mask[:, :, None], np.array([0.004, 0.004, 0.004], dtype=np.float32), bc_rgb)
    ndx = np.where(void_mask[:, :, None], np.array([0.5, 0.5, 1.0], dtype=np.float32), ndx)
    rough = np.where(void_mask, 0.98, rough)
    metal = np.where(void_mask, 0.0, metal)
    ao = np.where(void_mask, 0.0, ao)

    # Crisp beveled flange step grooves at U = 0.120 & U = 0.880 + collar shadow on copper
    x_step_l = 0.12 * SIZE
    x_step_r = 0.88 * SIZE
    for sx, dir_sign in ((x_step_l, 1.0), (x_step_r, -1.0)):
        dx = xx - sx
        dabs = np.abs(dx)
        gf = np.clip(1.0 - dabs / 12.0, 0.0, 1.0)
        gs = 0.5 - 0.5 * np.cos(np.pi * gf)
        bc_rgb *= (1.0 - 0.45 * gs)[:, :, None]
        ao *= 1.0 - 0.52 * gs
        # Directional step normal bevel in X
        step_nx = np.where((dabs > 0.5) & (dabs < 12.0), 0.65 * np.sign(dx) * np.sin(np.pi * gf), 0.0)
        step_n = np.broadcast_to(
            np.stack([np.clip(0.5 + step_nx, 0.0, 1.0), np.full_like(step_nx, 0.5), np.full_like(step_nx, 0.88)], axis=-1),
            (SIZE, SIZE, 3),
        ).copy()
        ndx = _blend_normals_dx(ndx, step_n, 0.85)
        # AO shadow bleed onto copper barrel next to flange collar
        barrel_shadow = np.clip(1.0 - (dx * dir_sign) / 48.0, 0.0, 1.0) * ((dx * dir_sign) > 0.0)
        bc_rgb *= (1.0 - 0.34 * (barrel_shadow ** 1.6))[:, :, None]
        ao *= 1.0 - 0.38 * (barrel_shadow ** 1.6)

    # 4. Stamp 12 evenly spaced wrought-iron / brass bolts around both flange collars
    #    plus staggered seam rivets along the longitudinal barrel weld
    flange_rivets: list[tuple[float, float]] = []
    for k in range(12):
        ry = (k + 0.5) * (SIZE / 12.0)
        flange_rivets.append((0.072 * SIZE, ry))
        flange_rivets.append((0.928 * SIZE, ry))
    _stamp_rivets(
        bc_rgb, ndx, ao, rough, metal,
        flange_rivets,
        radius=20.0,
        rivet_rgb=(0.24, 0.21, 0.18),
        rivet_metal=0.88,
        rivet_rough=0.48,
    )

    seam_rivets: list[tuple[float, float]] = []
    for m in range(8):
        rx = (0.19 + m * 0.088) * SIZE
        seam_rivets.append((rx, 16.0))
        seam_rivets.append((rx, float(SIZE - 16)))
    _stamp_rivets(
        bc_rgb, ndx, ao, rough, metal,
        seam_rivets,
        radius=11.0,
        rivet_rgb=(0.68, 0.34, 0.16),
        rivet_metal=0.86,
        rivet_rough=0.38,
    )

    # 5. Assemble RGBA BaseColor with selective MMU_Pipeline paint masks:
    #    void bore caps (U <= 0.012 | U >= 0.988) -> 255 (unpainted),
    #    brass flanges -> 0 (Secondary), copper barrel -> 96/255 (Primary).
    bc_rgba = np.ones((SIZE, SIZE, 4), dtype=np.float32)
    bc_rgba[..., :3] = np.clip(bc_rgb, 0.0, 1.0)
    bc_rgba[..., 3] = np.where(void_mask, 1.0, np.where(flange_mask, 0.0, 96.0 / 255.0))
    bc_u8 = (bc_rgba * 255.0).round().astype(np.uint8)
    assert int(bc_u8[:, :5, 3].min()) == 255 and int(bc_u8[:, -5:, 3].min()) == 255, "Bore void caps must stay Alpha=255"
    assert int(bc_u8[:, SIZE // 2, 3].mean()) == 96, "Copper pipe barrel must stay Alpha=96"

    mreo = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    mreo[..., 0] = np.clip(metal, 0.0, 1.0)
    mreo[..., 1] = np.clip(rough, 0.0, 1.0)
    mreo[..., 2] = 0.0
    mreo[..., 3] = np.clip(ao, 0.0, 1.0)

    Image.fromarray(bc_u8, "RGBA").save(OUT_DIR / "T_FF_CopperPipe_BC.png", optimize=True)
    Image.fromarray((np.clip(ndx, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        OUT_DIR / "T_FF_CopperPipe_N.png", optimize=True
    )
    Image.fromarray((mreo * 255.0).round().astype(np.uint8), "RGBA").save(
        OUT_DIR / "T_FF_CopperPipe_MREO.png", optimize=True
    )

    print(f"[OK] Generated 2048x2048 Tarnished Copper Pipe PBR atlas -> {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
