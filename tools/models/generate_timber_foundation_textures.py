#!/usr/bin/env python3
"""
Generate 2048x2048 seamlessly tiling PBR textures for standard Wooden Foundations
(replacing vanilla FicsitSet metal plates across early-game Tier 0/1).

Outputs to assets/textures/custom/timber_foundation/:
  - T_FF_TimberFoundation_BaseColor.png (sRGB RGB)
  - T_FF_TimberFoundation_NormalDX.png  (DirectX -Y normal RGB)
  - T_FF_TimberFoundation_ORM.png       (Linear RGB: R=AO, G=Roughness, B=Metallic)

Anti-tiling upgrades:
  - Draws uniquely varied crops from all 9 interior planks of brown_planks_03 (no single-plank cloning)
  - Uniform chamfered plank grooves & staggered end-butt joints modulo 2048px
  - Hand-driven blackened forged-iron nail heads flanking each butt joint & structural cross-joists
    with dark wood-tannin oxidation halos and true DirectX dome normals.

Run:
  .venv/bin/python tools/models/generate_timber_foundation_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
WOOD_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "brown_planks_03"
IRON_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron"
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "timber_foundation"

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
    tinted = np.empty_like(bc)
    tinted[..., 0] = np.clip(bc[..., 0] * 1.24 * brightness * warmth + 0.036, 0.0, 1.0)
    tinted[..., 1] = np.clip(bc[..., 1] * 0.97 * brightness + 0.014, 0.0, 1.0)
    tinted[..., 2] = np.clip(bc[..., 2] * 0.66 * brightness / warmth, 0.0, 1.0)
    return tinted


def _blend_normals_dx(base_n: np.ndarray, detail_n: np.ndarray, detail_weight: float = 0.78) -> np.ndarray:
    b = base_n * 2.0 - 1.0
    d = detail_n * 2.0 - 1.0
    nx = b[..., 0] + d[..., 0] * detail_weight
    ny = b[..., 1] + d[..., 1] * detail_weight
    nz = np.maximum(b[..., 2], 0.2)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def _stamp_forged_nail(
    bc_out: np.ndarray,
    n_out: np.ndarray,
    orm_out: np.ndarray,
    iron_bc: np.ndarray,
    iron_n: np.ndarray,
    iron_orm: np.ndarray,
    cx: float,
    cy: float,
    radius: float,
) -> None:
    """Stamp a square forged-iron rosehead nail with tannin halo wrapping modulo SIZE."""
    y0 = int(math_floor(cy - radius * 2.2))
    y1 = int(math_ceil(cy + radius * 2.2)) + 1
    x0 = int(math_floor(cx - radius * 2.2))
    x1 = int(math_ceil(cx + radius * 2.2)) + 1

    ys = (np.arange(y0, y1) % SIZE)[:, None]
    xs = (np.arange(x0, x1) % SIZE)[None, :]
    dy = ((ys.astype(np.float32) - cy + SIZE * 0.5) % SIZE) - SIZE * 0.5
    dx = ((xs.astype(np.float32) - cx + SIZE * 0.5) % SIZE) - SIZE * 0.5

    ndx, ndy = np.broadcast_arrays(dx / radius, dy / radius)
    cheb = np.maximum(np.abs(ndx), np.abs(ndy))

    # Wood tannin moisture ring + slight countersink AO around nail
    halo = (cheb >= 0.92) & (cheb < 1.95)
    if np.any(halo):
        h_falloff = np.clip(1.0 - (cheb[halo] - 0.92) / 1.03, 0.0, 1.0)
        hy, hx = np.broadcast_to(ys, cheb.shape)[halo], np.broadcast_to(xs, cheb.shape)[halo]
        bc_out[hy, hx] *= (1.0 - 0.34 * (h_falloff ** 1.4))[:, None]
        orm_out[hy, hx, 0] *= 1.0 - 0.38 * (h_falloff ** 1.4)

    nmask = cheb < 1.0
    if np.any(nmask):
        ny_idx, nx_idx = np.broadcast_to(ys, cheb.shape)[nmask], np.broadcast_to(xs, cheb.shape)[nmask]
        ldx = ndx[nmask]
        ldy = ndy[nmask]
        r2 = np.clip(ldx * ldx + ldy * ldy, 0.0, 0.92)
        nz_d = np.sqrt(1.0 - r2)
        # Faceted forged rosehead gleam brighter at crown, darker at chamfered rim
        crown = np.clip(1.18 - 0.35 * cheb[nmask], 0.72, 1.22)
        bc_out[ny_idx, nx_idx] = np.clip(iron_bc[ny_idx, nx_idx] * crown[:, None], 0.03, 0.38)
        # Verified DirectX tangent space: +X right = +dx, +Y down = +dy
        in_x = iron_n[ny_idx, nx_idx, 0] * 2.0 - 1.0
        in_y = iron_n[ny_idx, nx_idx, 1] * 2.0 - 1.0
        nx_f = np.clip(0.5 + 0.44 * ldx + 0.10 * in_x, 0.0, 1.0)
        ny_f = np.clip(0.5 + 0.44 * ldy + 0.10 * in_y, 0.0, 1.0)
        nz_f = np.clip(0.5 + 0.50 * nz_d, 0.0, 1.0)
        n_out[ny_idx, nx_idx, 0] = nx_f
        n_out[ny_idx, nx_idx, 1] = ny_f
        n_out[ny_idx, nx_idx, 2] = nz_f
        orm_out[ny_idx, nx_idx, 0] = np.clip(iron_orm[ny_idx, nx_idx, 0] * 0.85, 0.55, 0.95)
        orm_out[ny_idx, nx_idx, 1] = np.clip(iron_orm[ny_idx, nx_idx, 1] * 0.86, 0.30, 0.58)
        orm_out[ny_idx, nx_idx, 2] = 0.88


def math_floor(v: float) -> int:
    return int(np.floor(v))


def math_ceil(v: float) -> int:
    return int(np.ceil(v))


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    wood_bc = _load_rgb(WOOD_DIR / "T_brown_planks_03_BaseColor.png")
    wood_n = _load_rgb(WOOD_DIR / "T_brown_planks_03_NormalDX.png")
    wood_orm = _load_rgb(WOOD_DIR / "T_brown_planks_03_ORM.png")

    iron_bc = _load_rgb(IRON_DIR / "T_FF_WroughtIron_BaseColor.png")
    iron_n = _load_rgb(IRON_DIR / "T_FF_WroughtIron_NormalDX.png")
    iron_orm = _load_rgb(IRON_DIR / "T_FF_WroughtIron_ORM.png")

    # Prepare normalized 128px-wide strips from all 9 interior source planks (no baked-in seams!)
    num_planks = 16
    plank_w = SIZE // num_planks  # 128 px
    src_strips: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
    for sx0, sx1 in PLANK_SPANS_2K:
        p_bc = np.asarray(
            Image.fromarray((np.clip(wood_bc[:, sx0:sx1, :], 0.0, 1.0) * 255.0).astype(np.uint8)).resize(
                (plank_w, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        # Equalize plank luminance so no source plank turns noticeably washed-out or muddy
        luma_scale = 0.39 / max(float(p_bc.mean()), 0.16)
        p_bc = np.clip(p_bc * luma_scale, 0.0, 1.0)
        p_n = np.asarray(
            Image.fromarray((np.clip(wood_n[:, sx0:sx1, :], 0.0, 1.0) * 255.0).astype(np.uint8)).resize(
                (plank_w, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        p_orm = np.asarray(
            Image.fromarray((np.clip(wood_orm[:, sx0:sx1, :], 0.0, 1.0) * 255.0).astype(np.uint8)).resize(
                (plank_w, SIZE), Image.Resampling.BICUBIC
            ),
            dtype=np.float32,
        ) / 255.0
        src_strips.append((p_bc, p_n, p_orm))

    bc_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    n_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    orm_out = np.zeros((SIZE, SIZE, 3), dtype=np.float32)

    rng = np.random.default_rng(1420)
    # Permuted order across 16 columns so adjacent planks never share the same source knot
    plank_order = [0, 4, 7, 2, 6, 1, 8, 3, 5, 0, 7, 4, 1, 6, 3, 8]
    y_grid_norm = np.linspace(0.0, 2.0 * np.pi, SIZE, endpoint=False, dtype=np.float32)[:, None]

    for p in range(num_planks):
        x0 = p * plank_w
        x1 = x0 + plank_w
        s_bc, s_n, s_orm = src_strips[plank_order[p]]
        y_shift = int(rng.integers(0, SIZE))
        crop_bc = np.roll(s_bc, shift=y_shift, axis=0)
        crop_n = np.roll(s_n, shift=y_shift, axis=0)
        crop_orm = np.roll(s_orm, shift=y_shift, axis=0)
        if p % 2 == 1:
            crop_bc = crop_bc[:, ::-1, :]
            crop_n = crop_n[:, ::-1, :].copy()
            crop_n[..., 0] = 1.0 - crop_n[..., 0]
            crop_orm = crop_orm[:, ::-1, :]

        tone = float(rng.uniform(0.93, 1.07))
        warmth = float(rng.uniform(0.95, 1.05))
        graded = _tint_warm_oak(crop_bc, brightness=1.06 * tone, warmth=warmth)
        # Subtle longitudinal foot-wear polish along plank center
        wear_wave = 0.04 * np.sin(y_grid_norm * rng.integers(1, 3) + float(rng.uniform(0.0, 6.28)))
        bc_out[:, x0:x1, :] = np.clip(graded * (1.0 + wear_wave[:, :, None]), 0.0, 1.0)
        n_out[:, x0:x1, :] = crop_n
        orm_out[:, x0:x1, 0] = np.clip(crop_orm[:, :, 0], 0.45, 1.0)
        orm_out[:, x0:x1, 1] = np.clip(crop_orm[:, :, 1] * 0.90 - 0.06 * wear_wave, 0.46, 0.90)
        orm_out[:, x0:x1, 2] = 0.0

    # Uniform vertical chamfered plank seams every 128px modulo 2048
    x_grid = np.arange(SIZE, dtype=np.float32)[None, :]
    col_phase = (x_grid % plank_w) / float(plank_w)
    signed_x = np.where(col_phase < 0.5, col_phase, col_phase - 1.0) * plank_w
    dist_vx = np.abs(signed_x)
    seam_hw = 3.2
    vf = np.clip(1.0 - dist_vx / seam_hw, 0.0, 1.0)
    vsmooth = 0.5 - 0.5 * np.cos(np.pi * vf)

    bc_out *= 1.0 - 0.44 * vsmooth[:, :, None]
    orm_out[:, :, 0] *= 1.0 - 0.48 * vsmooth
    orm_out[:, :, 1] = np.clip(orm_out[:, :, 1] + 0.12 * vsmooth, 0.0, 0.95)

    vx_bevel = np.where((dist_vx > 0.2) & (dist_vx < seam_hw), np.sin(np.pi * vf), 0.0)
    nx_seam = np.where(signed_x >= 0.0, 0.72, -0.72) * vx_bevel
    nz_seam = np.sqrt(np.maximum(0.25, 1.0 - nx_seam * nx_seam))
    vseam_n = np.broadcast_to(
        np.stack([np.clip(nx_seam * 0.5 + 0.5, 0.0, 1.0), np.full_like(nx_seam, 0.5), nz_seam * 0.5 + 0.5], axis=-1),
        (SIZE, SIZE, 3),
    )

    # Staggered horizontal butt joints aligned to structural joist spacing (512px)
    y_grid = np.arange(SIZE, dtype=np.float32)[:, None]
    joint_map_bc = np.ones((SIZE, SIZE), dtype=np.float32)
    joint_map_ao = np.ones((SIZE, SIZE), dtype=np.float32)
    ny_joint = np.zeros((SIZE, SIZE), dtype=np.float32)

    butt_hw = 2.8
    # Irregular stagger table across 16 planks (avoids rigid staircase repeat)
    stagger_offsets = [0, 512, 256, 768, 256, 768, 0, 512, 768, 256, 512, 0, 512, 0, 768, 256]
    nail_coords: list[tuple[float, float]] = []

    for p in range(num_planks):
        x0 = p * plank_w
        x1 = x0 + plank_w
        joint_phase = float(stagger_offsets[p])
        joints_y = (joint_phase, (joint_phase + 1024.0) % SIZE)

        # Subtle board-to-board lengthwise tone variation between the two butt joints on this column
        end_tint = float(rng.uniform(0.95, 1.05))
        seg_mask = ((y_grid[:, 0] - joint_phase) % SIZE) < 1024.0
        bc_out[seg_mask, x0:x1, :] = np.clip(bc_out[seg_mask, x0:x1, :] * end_tint, 0.0, 1.0)

        for jy in joints_y:
            dy = ((y_grid[:, 0] - jy + SIZE * 0.5) % SIZE) - SIZE * 0.5
            ad = np.abs(dy)
            jf = np.clip(1.0 - ad / butt_hw, 0.0, 1.0)
            js = 0.5 - 0.5 * np.cos(np.pi * jf)
            joint_map_bc[:, x0:x1] = np.minimum(joint_map_bc[:, x0:x1], 1.0 - 0.44 * js[:, None])
            joint_map_ao[:, x0:x1] = np.minimum(joint_map_ao[:, x0:x1], 1.0 - 0.48 * js[:, None])
            bevel = np.where((ad > 0.2) & (ad < butt_hw), np.sin(np.pi * jf), 0.0)
            # In DirectX Y (down=+): below butt joint (dy > 0) wall slopes UP -> -Y_dx; wait: bevel face at bottom of board above joint (dy < 0) faces DOWN -> +Y_dx
            # Surface just below joint (dy > 0) has board edge beveling DOWN into seam -> faces UP (-Y_dx)!
            ny_joint[:, x0:x1] += (np.where(dy >= 0.0, -0.68, 0.68) * bevel)[:, None]

            # Paired nails pinning both board ends right beside every butt joint!
            for y_off in (-22.0, 22.0):
                for x_off in (26.0, plank_w - 26.0):
                    nail_coords.append(
                        (
                            x0 + x_off + float(rng.uniform(-2.0, 2.0)),
                            (jy + y_off + float(rng.uniform(-1.8, 1.8))) % SIZE,
                        )
                    )
        # Also nail intermediate joist crossing halfway between joints
        mid_joist = (joint_phase + 512.0) % SIZE
        for jy_m in (mid_joist, (mid_joist + 1024.0) % SIZE):
            for x_off in (26.0, plank_w - 26.0):
                nail_coords.append(
                    (
                        x0 + x_off + float(rng.uniform(-2.0, 2.0)),
                        (jy_m + float(rng.uniform(-1.8, 1.8))) % SIZE,
                    )
                )

    bc_out *= joint_map_bc[:, :, None]
    orm_out[:, :, 0] *= joint_map_ao
    nz_joint = np.sqrt(np.maximum(0.25, 1.0 - np.clip(ny_joint * ny_joint, 0.0, 0.75)))
    hseam_n = np.stack(
        [np.full_like(ny_joint, 0.5), np.clip(ny_joint * 0.5 + 0.5, 0.0, 1.0), nz_joint * 0.5 + 0.5],
        axis=-1,
    )

    n_out = _blend_normals_dx(n_out, vseam_n, 0.85)
    n_out = _blend_normals_dx(n_out, hseam_n, 0.85)

    # Stamp all forged-iron rosehead nails cleanly modulo 2048
    for nx, ny in nail_coords:
        _stamp_forged_nail(bc_out, n_out, orm_out, iron_bc, iron_n, iron_orm, nx, ny, radius=6.0)

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    n_u8 = (np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    orm_u8 = (np.clip(orm_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)

    row_diff = float(np.mean(np.abs(bc_out[0] - bc_out[-1])))
    col_diff = float(np.mean(np.abs(bc_out[:, 0] - bc_out[:, -1])))

    Image.fromarray(bc_u8, "RGB").save(OUT_DIR / "T_FF_TimberFoundation_BaseColor.png", optimize=True)
    Image.fromarray(n_u8, "RGB").save(OUT_DIR / "T_FF_TimberFoundation_NormalDX.png", optimize=True)
    Image.fromarray(orm_u8, "RGB").save(OUT_DIR / "T_FF_TimberFoundation_ORM.png", optimize=True)

    print(
        f"[OK] Generated 2048x2048 Wooden Foundation PBR set -> {OUT_DIR} "
        f"(nails={len(nail_coords)}, wrap edge diff: row={row_diff:.4f}, col={col_diff:.4f})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
