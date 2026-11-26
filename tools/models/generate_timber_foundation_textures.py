#!/usr/bin/env python3
"""
Generate 2048x2048 seamlessly tiling PBR textures for standard Wooden Foundations
(replacing vanilla FicsitSet metal plates across early-game Tier 0/1).

Outputs to assets/textures/custom/timber_foundation/:
  - T_FF_TimberFoundation_BaseColor.png (sRGB RGB)
  - T_FF_TimberFoundation_NormalDX.png  (DirectX -Y normal RGB)
  - T_FF_TimberFoundation_ORM.png       (Linear RGB: R=AO, G=Roughness, B=Metallic)

Tuned for SM_Foundation_FicsitSet_8x1_01..8x4_01 UV scale (U,V ~1.5-2.0 tiles / 8m):
  - 16 sturdy 128px warm-oak planks per 2048px width (~25cm wide boards in-game)
  - Chamfered vertical plank seams & staggered end-butt joints modulo 2048px
  - Dark wrought-iron deck nail heads along 512px cross-joist lines

Run:
  .venv/bin/python tools/models/generate_timber_foundation_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
WOOD_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "brown_planks_03"
IRON_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "metal_plate"
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "timber_foundation"

SIZE = 2048


def _load_rgb(path: Path, size: int = SIZE) -> np.ndarray:
    im = Image.open(path).convert("RGB").resize((size, size), Image.Resampling.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


def _tint_warm_oak(bc: np.ndarray, brightness: float = 1.0) -> np.ndarray:
    tinted = bc.copy()
    tinted[..., 0] = np.clip(bc[..., 0] * 1.24 * brightness + 0.038, 0.0, 1.0)
    tinted[..., 1] = np.clip(bc[..., 1] * 0.98 * brightness + 0.015, 0.0, 1.0)
    tinted[..., 2] = np.clip(bc[..., 2] * 0.68 * brightness, 0.0, 1.0)
    return tinted


def _blend_normals_dx(base_n: np.ndarray, detail_n: np.ndarray, detail_weight: float = 0.75) -> np.ndarray:
    b = base_n * 2.0 - 1.0
    d = detail_n * 2.0 - 1.0
    nx = b[..., 0] + d[..., 0] * detail_weight
    ny = b[..., 1] + d[..., 1] * detail_weight
    nz = np.maximum(b[..., 2], 0.2)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    wood_bc = _load_rgb(WOOD_DIR / "T_brown_planks_03_BaseColor.png")
    wood_n = _load_rgb(WOOD_DIR / "T_brown_planks_03_NormalDX.png")
    wood_orm = _load_rgb(WOOD_DIR / "T_brown_planks_03_ORM.png")

    iron_bc = _load_rgb(IRON_DIR / "T_metal_plate_BaseColor.png")

    # Clean vertical oak grain swatch from interior of plank #1 (256px wide, 2048px tall)
    src_bc = _tint_warm_oak(wood_bc[:, 48:304, :], brightness=1.06)
    src_n = wood_n[:, 48:304, :]
    src_orm = wood_orm[:, 48:304, :]

    bc_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    n_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    orm_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)

    num_planks = 16
    plank_w = SIZE // num_planks  # 128 px
    plank_tones = np.array(
        [1.02, 0.91, 1.07, 0.95, 1.00, 0.89, 1.05, 0.96, 1.04, 0.92, 1.08, 0.94, 0.99, 0.90, 1.06, 0.97],
        dtype=np.float32,
    )

    # Assemble 16 vertical planks with unique circular vertical shifts & x crops
    for p in range(num_planks):
        x0 = p * plank_w
        x1 = x0 + plank_w
        src_x = 16 + (p * 37) % 100
        y_shift = (p * 384) % SIZE
        crop_bc = np.roll(src_bc[:, src_x : src_x + plank_w, :], shift=y_shift, axis=0)
        crop_n = np.roll(src_n[:, src_x : src_x + plank_w, :], shift=y_shift, axis=0)
        crop_orm = np.roll(src_orm[:, src_x : src_x + plank_w, :], shift=y_shift, axis=0)
        if p % 2 == 1:
            crop_bc = crop_bc[:, ::-1, :]
            crop_n = crop_n[:, ::-1, :].copy()
            crop_n[..., 0] = 1.0 - crop_n[..., 0]  # Flip +X normal when horizontally mirrored
            crop_orm = crop_orm[:, ::-1, :]

        bc_out[:, x0:x1, :] = np.clip(crop_bc * plank_tones[p], 0.0, 1.0)
        n_out[:, x0:x1, :] = crop_n
        orm_out[:, x0:x1, 0] = np.clip(crop_orm[:, :, 0], 0.35, 1.0)  # AO
        orm_out[:, x0:x1, 1] = np.clip(crop_orm[:, :, 1] * 0.92, 0.48, 0.92)  # Roughness
        orm_out[:, x0:x1, 2] = 0.0  # Non-metallic wood

    # Vertical chamfered seams every 128px (modular wrap at x=0/2048)
    x_grid = np.arange(SIZE, dtype=np.float32)[None, :]
    col_phase = (x_grid % plank_w) / float(plank_w)  # [0, 1)
    signed_x = np.where(col_phase < 0.5, col_phase, col_phase - 1.0) * plank_w
    dist_vx = np.abs(signed_x)
    seam_hw = 3.0
    vf = np.clip(1.0 - dist_vx / seam_hw, 0.0, 1.0)
    vsmooth = 0.5 - 0.5 * np.cos(np.pi * vf)

    bc_out *= (1.0 - 0.42 * vsmooth[:, :, None])
    orm_out[:, :, 0] *= (1.0 - 0.45 * vsmooth)
    orm_out[:, :, 1] = np.clip(orm_out[:, :, 1] + 0.12 * vsmooth, 0.0, 0.96)

    # Vertical seam DirectX X-normal (+signed_x -> right side of seam faces right +X; -signed_x -> faces left -X)
    vx_bevel = np.where((dist_vx > 0.2) & (dist_vx < seam_hw), np.sin(np.pi * vf), 0.0)
    nx_seam = np.where(signed_x >= 0.0, 0.72, -0.72) * vx_bevel
    nz_seam = np.sqrt(np.maximum(0.25, 1.0 - nx_seam * nx_seam))
    vseam_n = np.broadcast_to(
        np.stack([np.clip(nx_seam * 0.5 + 0.5, 0.0, 1.0), np.full_like(nx_seam, 0.5), nz_seam * 0.5 + 0.5], axis=-1),
        (SIZE, SIZE, 3),
    )

    # Staggered horizontal butt joints (2 per 2048px board length, aligned to 512px joist grid)
    y_grid = np.arange(SIZE, dtype=np.float32)[:, None]
    joint_map_bc = np.ones((SIZE, SIZE), dtype=np.float32)
    joint_map_ao = np.ones((SIZE, SIZE), dtype=np.float32)
    ny_joint = np.zeros((SIZE, SIZE), dtype=np.float32)

    butt_hw = 2.6
    for p in range(num_planks):
        x0 = p * plank_w
        x1 = x0 + plank_w
        joint_phase = (p % 4) * 256.0
        for jy in (joint_phase, (joint_phase + 1024.0) % SIZE):
            dy = ((y_grid[:, 0] - jy + SIZE * 0.5) % SIZE) - SIZE * 0.5
            ad = np.abs(dy)
            jf = np.clip(1.0 - ad / butt_hw, 0.0, 1.0)
            js = 0.5 - 0.5 * np.cos(np.pi * jf)
            joint_map_bc[:, x0:x1] = np.minimum(joint_map_bc[:, x0:x1], 1.0 - 0.42 * js[:, None])
            joint_map_ao[:, x0:x1] = np.minimum(joint_map_ao[:, x0:x1], 1.0 - 0.46 * js[:, None])
            bevel = np.where((ad > 0.2) & (ad < butt_hw), np.sin(np.pi * jf), 0.0)
            # In DirectX -Y: pixels below butt joint (dy > 0) point UP (+green); above (dy < 0) point DOWN (-green)
            ny_joint[:, x0:x1] += (np.where(dy >= 0.0, 0.68, -0.68) * bevel)[:, None]

    bc_out *= joint_map_bc[:, :, None]
    orm_out[:, :, 0] *= joint_map_ao
    nz_joint = np.sqrt(np.maximum(0.25, 1.0 - np.clip(ny_joint * ny_joint, 0.0, 0.75)))
    hseam_n = np.stack(
        [np.full_like(ny_joint, 0.5), np.clip(ny_joint * 0.5 + 0.5, 0.0, 1.0), nz_joint * 0.5 + 0.5],
        axis=-1,
    )

    n_out = _blend_normals_dx(n_out, vseam_n, 0.85)
    n_out = _blend_normals_dx(n_out, hseam_n, 0.85)

    # Dark wrought-iron deck nail heads near butt joints & mid cross-joists (256, 768, 1280, 1792)
    yy_all, xx_all = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    iron_nail_rgb = np.clip(iron_bc * 0.42, 0.03, 0.18)
    for p in range(num_planks):
        x0 = p * plank_w
        cx_l = x0 + 26.0
        cx_r = x0 + plank_w - 26.0
        for ny in (128.0, 640.0, 1152.0, 1664.0):
            for nx in (cx_l, cx_r):
                dx = (xx_all - nx) / 5.5
                dy = (yy_all - ny) / 5.5
                # Square forged iron nail head with dome crown
                cheb = np.maximum(np.abs(dx), np.abs(dy))
                nmask = cheb < 1.0
                if np.any(nmask):
                    r2 = np.clip(dx[nmask] ** 2 + dy[nmask] ** 2, 0.0, 0.9)
                    nz_d = np.sqrt(1.0 - r2)
                    bc_out[nmask] = iron_nail_rgb[nmask] * 1.15
                    n_out[nmask, 0] = np.clip(0.5 + 0.42 * dx[nmask], 0.0, 1.0)
                    n_out[nmask, 1] = np.clip(0.5 - 0.42 * dy[nmask], 0.0, 1.0)
                    n_out[nmask, 2] = np.clip(0.5 + 0.5 * nz_d, 0.0, 1.0)
                    orm_out[nmask, 0] = 0.78
                    orm_out[nmask, 1] = 0.44
                    orm_out[nmask, 2] = 0.82
                halo = (cheb >= 1.0) & (cheb < 1.45)
                bc_out[halo] *= 0.72
                orm_out[halo, 0] *= 0.72

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    n_u8 = (np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    orm_u8 = (np.clip(orm_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)

    # Check edge continuity modulo 2048
    row_diff = float(np.mean(np.abs(bc_out[0] - bc_out[-1])))
    col_diff = float(np.mean(np.abs(bc_out[:, 0] - bc_out[:, -1])))

    Image.fromarray(bc_u8, "RGB").save(OUT_DIR / "T_FF_TimberFoundation_BaseColor.png", optimize=True)
    Image.fromarray(n_u8, "RGB").save(OUT_DIR / "T_FF_TimberFoundation_NormalDX.png", optimize=True)
    Image.fromarray(orm_u8, "RGB").save(OUT_DIR / "T_FF_TimberFoundation_ORM.png", optimize=True)

    print(
        f"[OK] Generated 2048x2048 Wooden Foundation PBR set -> {OUT_DIR} "
        f"(wrap edge diff: row={row_diff:.4f}, col={col_diff:.4f})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
