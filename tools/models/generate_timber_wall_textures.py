#!/usr/bin/env python3
"""
Generate 2048x2048 seamlessly tiling PBR textures for standard Wooden Palisade Walls
(replacing default FicsitSet orange metal wall plates across early-game Tier 0/1).

Outputs to assets/textures/custom/timber_wall/:
  - T_FF_TimberWall_BaseColor.png (sRGB RGB)
  - T_FF_TimberWall_NormalDX.png  (DirectX -Y normal RGB)
  - T_FF_TimberWall_ORM.png       (Linear RGB: R=AO, G=Roughness, B=Metallic)

Anti-tiling & PBR upgrades:
  - Draws varied grain crops from all 9 interior planks of brown_planks_03 (no single-plank cloning)
  - Properly rotates DirectX wood grain normals (nx' = +ny, ny' = -nx) onto horizontal battens
  - Adds subtle vertical rain-runoff weathering below batten ledges & hand-driven forged iron spikes
    using T_FF_WroughtIron instead of industrial diamond-plate.

Run:
  .venv/bin/python tools/models/generate_timber_wall_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
WOOD_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "brown_planks_03"
IRON_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron"
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "timber_wall"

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


def _tint_oak(bc: np.ndarray, brightness: float = 1.0, warmth: float = 1.0) -> np.ndarray:
    tinted = np.empty_like(bc)
    tinted[..., 0] = np.clip(bc[..., 0] * 1.18 * brightness * warmth + 0.030, 0.0, 1.0)
    tinted[..., 1] = np.clip(bc[..., 1] * 0.94 * brightness + 0.012, 0.0, 1.0)
    tinted[..., 2] = np.clip(bc[..., 2] * 0.64 * brightness / warmth, 0.0, 1.0)
    return tinted


def _blend_normals_dx(base_n: np.ndarray, detail_n: np.ndarray, detail_weight: float = 0.8) -> np.ndarray:
    b = base_n * 2.0 - 1.0
    d = detail_n * 2.0 - 1.0
    nx = b[..., 0] + d[..., 0] * detail_weight
    ny = b[..., 1] + d[..., 1] * detail_weight
    nz = np.maximum(b[..., 2], 0.2)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def _rotate_ndx_90ccw(n_dx: np.ndarray) -> np.ndarray:
    """Rotate a DirectX normal map 90 deg CCW matching np.rot90(..., k=1): (nx', ny') = (ny, -nx)."""
    r = np.rot90(n_dx, k=1)
    return np.stack([r[..., 1], 1.0 - r[..., 0], r[..., 2]], axis=-1)


def _stamp_forged_spike(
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
    y0 = int(np.floor(cy - radius * 2.2))
    y1 = int(np.ceil(cy + radius * 2.2)) + 1
    x0 = int(np.floor(cx - radius * 2.2))
    x1 = int(np.ceil(cx + radius * 2.2)) + 1

    ys = (np.arange(y0, y1) % SIZE)[:, None]
    xs = (np.arange(x0, x1) % SIZE)[None, :]
    dy = ((ys.astype(np.float32) - cy + SIZE * 0.5) % SIZE) - SIZE * 0.5
    dx = ((xs.astype(np.float32) - cx + SIZE * 0.5) % SIZE) - SIZE * 0.5
    ndx, ndy = np.broadcast_arrays(dx / radius, dy / radius)
    cheb = np.maximum(np.abs(ndx), np.abs(ndy))

    halo = (cheb >= 0.92) & (cheb < 1.95)
    if np.any(halo):
        hf = np.clip(1.0 - (cheb[halo] - 0.92) / 1.03, 0.0, 1.0)
        hy, hx = np.broadcast_to(ys, cheb.shape)[halo], np.broadcast_to(xs, cheb.shape)[halo]
        bc_out[hy, hx] *= (1.0 - 0.36 * (hf ** 1.4))[:, None]
        orm_out[hy, hx, 0] *= 1.0 - 0.40 * (hf ** 1.4)

    nmask = cheb < 1.0
    if np.any(nmask):
        hy, hx = np.broadcast_to(ys, cheb.shape)[nmask], np.broadcast_to(xs, cheb.shape)[nmask]
        ldx = ndx[nmask]
        ldy = ndy[nmask]
        r2 = np.clip(ldx * ldx + ldy * ldy, 0.0, 0.92)
        nz_d = np.sqrt(1.0 - r2)
        crown = np.clip(1.18 - 0.35 * cheb[nmask], 0.72, 1.22)
        bc_out[hy, hx] = np.clip(iron_bc[hy, hx] * crown[:, None], 0.03, 0.38)
        in_x = iron_n[hy, hx, 0] * 2.0 - 1.0
        in_y = iron_n[hy, hx, 1] * 2.0 - 1.0
        n_out[hy, hx, 0] = np.clip(0.5 + 0.44 * ldx + 0.10 * in_x, 0.0, 1.0)
        n_out[hy, hx, 1] = np.clip(0.5 + 0.44 * ldy + 0.10 * in_y, 0.0, 1.0)
        n_out[hy, hx, 2] = np.clip(0.5 + 0.50 * nz_d, 0.0, 1.0)
        orm_out[hy, hx, 0] = np.clip(iron_orm[hy, hx, 0] * 0.85, 0.55, 0.95)
        orm_out[hy, hx, 1] = np.clip(iron_orm[hy, hx, 1] * 0.86, 0.30, 0.58)
        orm_out[hy, hx, 2] = 0.88


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    wood_bc = _load_rgb(WOOD_DIR / "T_brown_planks_03_BaseColor.png")
    wood_n = _load_rgb(WOOD_DIR / "T_brown_planks_03_NormalDX.png")
    wood_orm = _load_rgb(WOOD_DIR / "T_brown_planks_03_ORM.png")

    iron_bc = _load_rgb(IRON_DIR / "T_FF_WroughtIron_BaseColor.png")
    iron_n = _load_rgb(IRON_DIR / "T_FF_WroughtIron_NormalDX.png")
    iron_orm = _load_rgb(IRON_DIR / "T_FF_WroughtIron_ORM.png")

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
        p_bc = np.clip(p_bc * (0.39 / max(float(p_bc.mean()), 0.16)), 0.0, 1.0)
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

    rng = np.random.default_rng(2810)
    plank_order = [1, 5, 8, 3, 7, 2, 0, 6, 4, 8, 2, 5, 1, 7, 3, 0]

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

        tone = float(rng.uniform(0.92, 1.08))
        warmth = float(rng.uniform(0.95, 1.05))
        bc_out[:, x0:x1, :] = _tint_oak(crop_bc, brightness=1.03 * tone, warmth=warmth)
        n_out[:, x0:x1, :] = crop_n
        orm_out[:, x0:x1, 0] = np.clip(crop_orm[:, :, 0], 0.42, 1.0)
        orm_out[:, x0:x1, 1] = np.clip(crop_orm[:, :, 1] * 0.94, 0.58, 0.92)
        orm_out[:, x0:x1, 2] = 0.0

    # Vertical chamfered plank seams modulo 128px
    x_grid = np.arange(SIZE, dtype=np.float32)[None, :]
    col_phase = (x_grid % plank_w) / float(plank_w)
    signed_x = np.where(col_phase < 0.5, col_phase, col_phase - 1.0) * plank_w
    dist_vx = np.abs(signed_x)
    seam_hw = 3.2
    vf = np.clip(1.0 - dist_vx / seam_hw, 0.0, 1.0)
    vsmooth = 0.5 - 0.5 * np.cos(np.pi * vf)

    bc_out *= 1.0 - 0.46 * vsmooth[:, :, None]
    orm_out[:, :, 0] *= 1.0 - 0.48 * vsmooth
    orm_out[:, :, 1] = np.clip(orm_out[:, :, 1] + 0.12 * vsmooth, 0.0, 0.96)

    vx_bevel = np.where((dist_vx > 0.2) & (dist_vx < seam_hw), np.sin(np.pi * vf), 0.0)
    nx_seam = np.where(signed_x >= 0.0, 0.74, -0.74) * vx_bevel
    nz_seam = np.sqrt(np.maximum(0.25, 1.0 - nx_seam * nx_seam))
    vseam_n = np.broadcast_to(
        np.stack([np.clip(nx_seam * 0.5 + 0.5, 0.0, 1.0), np.full_like(nx_seam, 0.5), nz_seam * 0.5 + 0.5], axis=-1),
        (SIZE, SIZE, 3),
    )
    n_out = _blend_normals_dx(n_out, vseam_n, 0.86)

    # Assemble clean horizontal oak batten sheet from seam-free interior planks (rotated 90 deg CCW)
    clean_batten_strip_bc = np.concatenate([s[0] for s in src_strips], axis=1)  # 2048 x 1152
    batten_src_bc = np.asarray(
        Image.fromarray((clean_batten_strip_bc * 255.0).astype(np.uint8)).resize((SIZE, SIZE), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    clean_batten_strip_n = np.concatenate([s[1] for s in src_strips], axis=1)
    batten_src_n = np.asarray(
        Image.fromarray((clean_batten_strip_n * 255.0).astype(np.uint8)).resize((SIZE, SIZE), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    clean_batten_strip_orm = np.concatenate([s[2] for s in src_strips], axis=1)
    batten_src_orm = np.asarray(
        Image.fromarray((clean_batten_strip_orm * 255.0).astype(np.uint8)).resize((SIZE, SIZE), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0

    batten_bc_full = _tint_oak(np.rot90(batten_src_bc, k=1), brightness=0.72, warmth=0.98)
    batten_n_full = _rotate_ndx_90ccw(batten_src_n)
    batten_orm_full = np.rot90(batten_src_orm, k=1)

    # Periodic subtle horizontal weathering modulation (simulates rain runoff streaks under battens)
    col_x = np.arange(SIZE, dtype=np.float32)
    runoff_wave = (
        0.5
        + 0.25 * np.sin(2.0 * np.pi * col_x / 128.0 + 0.4)
        + 0.15 * np.sin(2.0 * np.pi * 3.0 * col_x / SIZE + 1.1)
        + 0.10 * np.sin(2.0 * np.pi * 11.0 * col_x / SIZE + 2.5)
    )

    y_vals = np.arange(SIZE, dtype=np.float32)[:, None]
    batten_centers = (192.0, 1024.0, 1856.0)
    batten_hh = 64.0
    bevel_w = 10.0

    for yc in batten_centers:
        dy = ((y_vals - yc + SIZE * 0.5) % SIZE) - SIZE * 0.5
        ad = np.abs(dy)
        # AO shadow skirt + downward rain-streak weathering directly below each batten
        skirt = (ad >= batten_hh) & (ad < batten_hh + 34.0)
        if np.any(skirt):
            s_idx = np.where(skirt[:, 0])[0]
            dist_from_edge = ad[s_idx, 0] - batten_hh
            below = dy[s_idx, 0] > 0.0
            reach = np.where(below, 34.0, 16.0)
            t = np.clip(1.0 - dist_from_edge / reach, 0.0, 1.0)
            streak_mod = np.where(below[:, None], 0.78 + 0.22 * runoff_wave[None, :], np.ones((1, SIZE), dtype=np.float32))
            shadow = 1.0 - (0.34 * t[:, None] * streak_mod)
            bc_out[s_idx] *= shadow[:, :, None]
            orm_out[s_idx, :, 0] *= shadow

        mask_rows = np.where(ad[:, 0] < batten_hh)[0]
        if len(mask_rows) > 0:
            edge_dist = batten_hh - ad[mask_rows, 0]
            bev = np.clip(1.0 - edge_dist / bevel_w, 0.0, 1.0)
            bc_band = batten_bc_full[mask_rows] * (1.0 - 0.26 * bev[:, None, None])
            bc_out[mask_rows] = bc_band
            orm_out[mask_rows, :, 0] = np.clip(batten_orm_full[mask_rows, :, 0] * (1.0 - 0.28 * bev[:, None]), 0.35, 0.98)
            orm_out[mask_rows, :, 1] = np.clip(batten_orm_full[mask_rows, :, 1] * 0.90, 0.55, 0.90)
            orm_out[mask_rows, :, 2] = 0.0

            # Blend batten bevel DX normal (top edge dy<0 faces UP=-Y_dx; bottom dy>0 faces DOWN=+Y_dx) WITH rotated grain normal!
            ny_bev = np.where(dy[mask_rows, 0] < 0.0, -0.62, 0.62) * np.sin(0.5 * np.pi * bev)
            nz_bev = np.sqrt(np.maximum(0.25, 1.0 - ny_bev * ny_bev))
            bev_n = np.broadcast_to(
                np.stack(
                    [
                        np.full_like(ny_bev, 0.5),
                        np.clip(0.5 + 0.5 * ny_bev, 0.0, 1.0),
                        np.clip(0.5 + 0.5 * nz_bev, 0.0, 1.0),
                    ],
                    axis=-1,
                )[:, None, :],
                (len(mask_rows), SIZE, 3),
            )
            n_out[mask_rows] = _blend_normals_dx(batten_n_full[mask_rows], bev_n, detail_weight=0.88)

    # Forged wrought-iron square rosehead spikes with subtle organic jitter pinning every plank to battens
    for p in range(num_planks):
        x0 = p * plank_w
        cx_l = x0 + 30.0
        cx_r = x0 + plank_w - 30.0
        for yc in batten_centers:
            for nx in (cx_l, cx_r):
                jx = nx + float(rng.uniform(-2.0, 2.0))
                jy = (yc + float(rng.uniform(-2.2, 2.2))) % SIZE
                _stamp_forged_spike(bc_out, n_out, orm_out, iron_bc, iron_n, iron_orm, jx, jy, radius=6.4)

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    n_u8 = (np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    orm_u8 = (np.clip(orm_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)

    row_diff = float(np.mean(np.abs(bc_out[0] - bc_out[-1])))
    col_diff = float(np.mean(np.abs(bc_out[:, 0] - bc_out[:, -1])))

    Image.fromarray(bc_u8, "RGB").save(OUT_DIR / "T_FF_TimberWall_BaseColor.png", optimize=True)
    Image.fromarray(n_u8, "RGB").save(OUT_DIR / "T_FF_TimberWall_NormalDX.png", optimize=True)
    Image.fromarray(orm_u8, "RGB").save(OUT_DIR / "T_FF_TimberWall_ORM.png", optimize=True)

    print(
        f"[OK] Generated 2048x2048 Wooden Wall PBR set -> {OUT_DIR} "
        f"(wrap edge diff: row={row_diff:.4f}, col={col_diff:.4f})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
