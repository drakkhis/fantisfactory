#!/usr/bin/env python3
"""
Generate 4 seamless 2048x2048 architectural PBR texture sets for Customizer Phase 3:
  1. assets/textures/custom/polished_marble/T_FF_PolishedMarble_{BaseColor,NormalDX,ORM}.png
     (replaces Coated Concrete Foundations -> Burnished Marble Flagstone)
  2. assets/textures/custom/riveted_iron_deck/T_FF_RivetedIronDeck_{BaseColor,NormalDX,ORM}.png
     (replaces Grip Metal Foundations -> Riveted Iron Decking)
  3. assets/textures/custom/iron_bastion_wall/T_FF_IronBastionWall_{BaseColor,NormalDX,ORM}.png
     (replaces Steel Walls -> Iron-Clad Bastion Wall)
  4. assets/textures/custom/patina_copper_roof/T_FF_PatinaCopperRoof_{BaseColor,NormalDX,ORM}.png
     (replaces Metal Roofs -> Patina Copper Standing-Seam Roof)

All NormalDX maps are derived from explicit wrap-periodic heightfields using
DirectX tangent polarity (+X right, +Y down => nx = -dh/dx, ny = -dh/dy).

Run:
  .venv/bin/python tools/models/generate_phase3_arch_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
UE_READY = REPO_ROOT / "assets" / "textures" / "ue_ready"
CUSTOM = REPO_ROOT / "assets" / "textures" / "custom"

SIZE = 2048


def _load_rgb(path: Path, size: int = SIZE) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    if im.size != (size, size):
        im = im.resize((size, size), Image.Resampling.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


def _save_triplet(out_dir: Path, stem: str, bc: np.ndarray, ndx: np.ndarray, orm: np.ndarray) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for arr in (bc, ndx, orm):
        if arr.shape != (SIZE, SIZE, 3):
            raise ValueError(f"{stem}: expected {(SIZE, SIZE, 3)}, got {arr.shape}")
    Image.fromarray((np.clip(bc, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        out_dir / f"{stem}_BaseColor.png", optimize=True
    )
    Image.fromarray((np.clip(ndx, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        out_dir / f"{stem}_NormalDX.png", optimize=True
    )
    Image.fromarray((np.clip(orm, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        out_dir / f"{stem}_ORM.png", optimize=True
    )
    print(
        f"[OK] {stem} -> {out_dir} "
        f"(BC mean={bc.mean(axis=(0, 1)).round(3).tolist()}, "
        f"Rough={orm[..., 1].mean():.3f}, Metal={orm[..., 2].mean():.3f})"
    )


def _height_to_normal_dx(height: np.ndarray, strength: float = 1.0) -> np.ndarray:
    """Convert periodic scalar heightfield (higher = raised) into DirectX NormalDX RGB in [0, 1]."""
    dh_dx = 0.5 * (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    dh_dy = 0.5 * (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * strength
    nx = -dh_dx
    ny = -dh_dy
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.clip(np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1) * 0.5 + 0.5, 0.0, 1.0)


def _blend_normals_dx(base_n: np.ndarray, overlay_n: np.ndarray, weight: float = 1.0) -> np.ndarray:
    """Reoriented detail normal blend in DirectX tangent space."""
    b = base_n * 2.0 - 1.0
    o = overlay_n * 2.0 - 1.0
    nx = b[..., 0] + o[..., 0] * weight
    ny = b[..., 1] + o[..., 1] * weight
    nz = np.maximum(0.15, b[..., 2] * o[..., 2])
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.clip(np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1) * 0.5 + 0.5, 0.0, 1.0)


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _periodic_coord_dist(coord: np.ndarray, center: float, period: float = float(SIZE)) -> np.ndarray:
    return np.abs(((coord - center + 0.5 * period) % period) - 0.5 * period)


def _add_domed_rivets(
    height: np.ndarray,
    rivet_mask: np.ndarray,
    halo_ao: np.ndarray,
    centers_xy: list[tuple[float, float]],
    radius: float = 13.0,
    dome_height: float = 1.8,
) -> None:
    """Stamp wrap-periodic domed iron rivets into heightfield & AO halo."""
    y_i = np.arange(int(-radius * 2), int(radius * 2) + 1)
    x_i = np.arange(int(-radius * 2), int(radius * 2) + 1)
    dy_g, dx_g = np.meshgrid(y_i.astype(np.float32), x_i.astype(np.float32), indexing="ij")
    r_g = np.sqrt(dx_g * dx_g + dy_g * dy_g) / radius
    dome = np.where(r_g < 1.0, dome_height * np.sqrt(np.maximum(0.0, 1.0 - r_g * r_g * 0.92)), 0.0)
    ring_ao = np.clip((r_g - 0.85) / 0.85, 0.0, 1.0)
    halo = np.where((r_g >= 0.85) & (r_g < 1.70), 0.62 + 0.38 * ring_ao, 1.0)

    for cx, cy in centers_xy:
        ys = (np.rint(cy).astype(int) + y_i) % SIZE
        xs = (np.rint(cx).astype(int) + x_i) % SIZE
        yy, xx = np.meshgrid(ys, xs, indexing="ij")
        height[yy, xx] = np.maximum(height[yy, xx], dome)
        rivet_mask[yy, xx] = np.maximum(rivet_mask[yy, xx], np.clip(1.0 - (r_g - 0.82) / 0.18, 0.0, 1.0))
        halo_ao[yy, xx] = np.minimum(halo_ao[yy, xx], halo)


def _generate_polished_marble() -> None:
    src_bc = _load_rgb(UE_READY / "Marble012" / "T_Marble012_BaseColor.png")
    src_n = _load_rgb(UE_READY / "Marble012" / "T_Marble012_NormalDX.png")
    src_orm = _load_rgb(UE_READY / "Marble012" / "T_Marble012_ORM.png")

    y_idx = np.arange(SIZE, dtype=np.int32)
    x_idx = np.arange(SIZE, dtype=np.int32)
    yy, xx = np.meshgrid(y_idx, x_idx, indexing="ij")

    tile = 512
    row = yy // tile  # 0..3
    col = xx // tile  # 0..3 (aligned 4x4 flagstone grid for exact 4-way 0/90/180/270 rotational tiling)

    # Warm Ivory/Cream burnished marble flagstone palette with subtle slab-to-slab tonal variation
    slab_luma = np.array(
        [
            [1.00, 0.96, 1.03, 0.97],
            [0.97, 1.03, 0.95, 1.01],
            [1.02, 0.95, 1.00, 0.96],
            [0.96, 1.01, 0.97, 1.03],
        ],
        dtype=np.float32,
    )
    slab_warm = np.array(
        [
            [1.00, 1.03, 0.98, 1.01],
            [1.02, 0.98, 1.02, 0.99],
            [0.98, 1.02, 1.00, 1.02],
            [1.01, 0.99, 1.03, 0.98],
        ],
        dtype=np.float32,
    )
    # Sample unique crop per slab (shifted & optionally flipped so veining never repeats gridwise)
    flip_u = ((row + col) % 2) == 1
    sx = (xx + (row * 317 + col * 571)) % SIZE
    sy = (yy + (row * 439 + col * 211)) % SIZE
    sx = np.where(flip_u, (SIZE - 1 - sx), sx)

    bc = src_bc[sy, sx].copy()
    n_base = src_n[sy, sx].copy()
    n_base[..., 0] = np.where(flip_u, 1.0 - n_base[..., 0], n_base[..., 0])
    orm_base = src_orm[sy, sx].copy()

    luma_mod = slab_luma[row, col]
    warm_mod = slab_warm[row, col]
    # Shift cool grey Marble012 into warm cream-travertine cathedral flagstone
    bc[..., 0] = np.clip(bc[..., 0] * 1.03 * luma_mod * warm_mod, 0.0, 0.95)
    bc[..., 1] = np.clip(bc[..., 1] * 0.99 * luma_mod, 0.0, 0.93)
    bc[..., 2] = np.clip(bc[..., 2] * 0.89 * luma_mod / warm_mod, 0.0, 0.88)

    # Periodic ashlar bevel & lime mortar joints (symmetric along X and Y borders)
    d_y = _periodic_coord_dist(yy.astype(np.float32) % tile, 0.0, float(tile))
    d_x = _periodic_coord_dist(xx.astype(np.float32) % tile, 0.0, float(tile))
    d_edge = np.minimum(d_x, d_y)

    bevel = _smoothstep(3.5, 11.5, d_edge)  # 0 inside groove, 1 on slab face
    mortar = 1.0 - _smoothstep(1.5, 4.8, d_edge)

    height = bevel * 2.2
    seam_n = _height_to_normal_dx(height, strength=1.2)
    flat_n = np.array([0.5, 0.5, 1.0], dtype=np.float32)[None, None, :]
    n_face = flat_n * (1.0 - bevel[:, :, None]) + n_base * bevel[:, :, None]
    ndx = _blend_normals_dx(n_face, seam_n, weight=0.95)

    # Warm gold-ivory lime mortar & subtle shadow in bevel
    mortar_col = np.array([0.46, 0.42, 0.36], dtype=np.float32)[None, None, :]
    bc = bc * (0.86 + 0.14 * bevel[:, :, None]) * (1.0 - mortar[:, :, None]) + mortar_col * mortar[:, :, None]

    orm = np.empty_like(orm_base)
    orm[..., 0] = np.clip(0.54 + 0.46 * bevel, 0.48, 1.0)  # AO
    face_rough = np.clip(0.24 + orm_base[..., 1] * 0.65, 0.24, 0.44)
    orm[..., 1] = np.clip(face_rough * (1.0 - mortar) + 0.80 * mortar, 0.24, 0.85)  # Satin marble
    orm[..., 2] = 0.02 * (1.0 - mortar)

    _save_triplet(CUSTOM / "polished_marble", "T_FF_PolishedMarble", bc, ndx, orm)


def _periodic_fbm_field(size: int, seed: int, octaves: list[tuple[int, float]]) -> np.ndarray:
    rng = np.random.default_rng(seed)
    total = np.zeros((size, size), dtype=np.float32)
    amp_sum = 0.0
    yy = np.fft.fftfreq(size)[:, None] * size
    xx = np.fft.fftfreq(size)[None, :] * size
    r2 = xx * xx + yy * yy
    for cutoff, weight in octaves:
        white = rng.standard_normal((size, size))
        spec = np.fft.fft2(white)
        band = np.fft.ifft2(spec * np.exp(-r2 / (2.0 * float(cutoff) ** 2))).real.astype(np.float32)
        band -= band.mean()
        total += (band / (float(band.std()) + 1e-8)) * float(weight)
        amp_sum += float(weight)
    return np.clip(0.5 + 0.19 * (total / max(amp_sum, 1e-6)), 0.0, 1.0)


def _generate_cobble_foundation() -> None:
    """8x8 hand-laid Basalt Cobblestone foundation texture that is 4-way (0/90/180/270) rotationally seamless.

    Every stone stays strictly clear of the perimeter half-joint so adjacent foundations form normal-width
    sandy-moss joints with zero sliced cobbles at any orientation while rotating naturally with the part.
    """
    plaster_bc = _load_rgb(UE_READY / "clay_plaster" / "T_clay_plaster_BaseColor.png")
    plaster_n = _load_rgb(UE_READY / "clay_plaster" / "T_clay_plaster_NormalDX.png")
    plaster_orm = _load_rgb(UE_READY / "clay_plaster" / "T_clay_plaster_ORM.png")

    rock_bc = _load_rgb(UE_READY / "Rock064" / "T_Rock064_BaseColor.png")
    rock_n = _load_rgb(UE_READY / "Rock064" / "T_Rock064_NormalDX.png")
    rock_orm = _load_rgb(UE_READY / "Rock064" / "T_Rock064_ORM.png")

    m_bc = _load_rgb(UE_READY / "Marble012" / "T_Marble012_BaseColor.png")
    m_n = _load_rgb(UE_READY / "Marble012" / "T_Marble012_NormalDX.png")

    mon_bc = _load_rgb(UE_READY / "monastery_stone_floor" / "T_monastery_stone_floor_BaseColor.png")
    mon_n = _load_rgb(UE_READY / "monastery_stone_floor" / "T_monastery_stone_floor_NormalDX.png")

    # Desaturated earthy basalt stone donor + photogrammetry micro-grain
    r_luma = 0.299 * rock_bc[..., 0] + 0.587 * rock_bc[..., 1] + 0.114 * rock_bc[..., 2]
    m_luma = 0.299 * m_bc[..., 0] + 0.587 * m_bc[..., 1] + 0.114 * m_bc[..., 2]
    p_luma = 0.299 * plaster_bc[..., 0] + 0.587 * plaster_bc[..., 1] + 0.114 * plaster_bc[..., 2]
    grain_fbm = _periodic_fbm_field(SIZE, seed=1301, octaves=[(16, 0.35), (56, 0.35), (160, 0.30)])
    grit_fbm = _periodic_fbm_field(SIZE, seed=1409, octaves=[(48, 0.45), (140, 0.35), (320, 0.20)])
    moss_fbm = _periodic_fbm_field(SIZE, seed=1511, octaves=[(24, 0.45), (72, 0.35), (200, 0.20)])

    stone_luma = np.clip(0.42 * r_luma + 0.28 * m_luma + 0.18 * p_luma + 0.12 * grain_fbm, 0.08, 0.72)
    stone_donor_bc = np.stack(
        [stone_luma * 1.03, stone_luma * 0.96, stone_luma * 0.85], axis=-1
    ) * 0.88 + plaster_bc * 0.12
    stone_donor_n = _blend_normals_dx(
        _blend_normals_dx(rock_n, plaster_n, 0.55),
        _blend_normals_dx(m_n, _height_to_normal_dx(grain_fbm, 3.2), 0.50),
        0.45,
    )
    stone_donor_rough = np.clip(0.55 * rock_orm[..., 1] + 0.30 * plaster_orm[..., 1] + 0.15, 0.56, 0.90)

    # Sandy limestone grit mortar bed (matches T_cobblestone_01 warm sandy-grey grit between tight stones)
    mortar_base_col = np.array([0.39, 0.34, 0.27], dtype=np.float32)[None, None, :]
    mortar_bc = np.clip(
        mortar_base_col * (0.80 + 0.40 * grit_fbm[:, :, None]) * 0.72 + mon_bc * 0.28,
        0.16,
        0.65,
    )
    mortar_n = _blend_normals_dx(_height_to_normal_dx(grit_fbm, 3.0), mon_n, 0.45)

    n_cells = 8
    cell = SIZE // n_cells  # 256 px (~1.0m cobbles on an 8m foundation)
    rng = np.random.default_rng(8421)

    stone_height = np.zeros((SIZE, SIZE), dtype=np.float32)
    stone_mask = np.zeros((SIZE, SIZE), dtype=np.float32)
    stone_bc_accum = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    stone_n_accum = np.broadcast_to(np.array([0.5, 0.5, 1.0], dtype=np.float32), (SIZE, SIZE, 3)).copy()
    stone_rough_accum = np.full((SIZE, SIZE), 0.72, dtype=np.float32)
    stone_ao_accum = np.ones((SIZE, SIZE), dtype=np.float32)

    pad = 152
    for r in range(n_cells):
        for c in range(n_cells):
            base_cx = (c + 0.5) * cell
            base_cy = (r + 0.5) * cell

            # Subtle organic center jitter while keeping outer row/col margin symmetric across tile borders
            jx = float(rng.uniform(-7.0, 7.0))
            jy = float(rng.uniform(-7.0, 7.0))
            if c == 0:
                jx = float(rng.uniform(0.0, 6.0))
            elif c == n_cells - 1:
                jx = float(rng.uniform(-6.0, 0.0))
            if r == 0:
                jy = float(rng.uniform(0.0, 6.0))
            elif r == n_cells - 1:
                jy = float(rng.uniform(-6.0, 0.0))

            cx = base_cx + jx
            cy = base_cy + jy

            x0 = max(0, int(np.floor(cx - pad)))
            x1 = min(SIZE, int(np.ceil(cx + pad)))
            y0 = max(0, int(np.floor(cy - pad)))
            y1 = min(SIZE, int(np.ceil(cy + pad)))
            ys = np.arange(y0, y1, dtype=np.float32)[:, None]
            xs = np.arange(x0, x1, dtype=np.float32)[None, :]

            dx = xs - cx
            dy = ys - cy
            ang = float(rng.uniform(-0.14, 0.14))
            ca, sa = float(np.cos(ang)), float(np.sin(ang))
            lx = dx * ca + dy * sa
            ly = -dx * sa + dy * ca

            # Tightly packed squarish hand-split medieval cobbles (~224-236px across 256px cell -> 20-32px joints)
            rx = float(rng.uniform(111.0, 120.0))
            ry = float(rng.uniform(111.0, 120.0))
            # Clamp outward border to exact 9..11px half-joint so 2 adjacent tiles form ~18-22px normal joints!
            if c == 0:
                rx = min(rx, cx - 10.0)
            elif c == n_cells - 1:
                rx = min(rx, (SIZE - 1 - cx) - 10.0)
            if r == 0:
                ry = min(ry, cy - 10.0)
            elif r == n_cells - 1:
                ry = min(ry, (SIZE - 1 - cy) - 10.0)

            p_exp = float(rng.uniform(3.6, 5.8))
            u = lx / rx
            v = ly / ry
            d_sq = (np.abs(u) ** p_exp + np.abs(v) ** p_exp + 1e-6) ** (1.0 / p_exp)
            phi = np.arctan2(v, u)

            a2, p2 = float(rng.uniform(0.0, 0.035)), float(rng.uniform(0, 2 * np.pi))
            a3, p3 = float(rng.uniform(0.015, 0.05)), float(rng.uniform(0, 2 * np.pi))
            a5, p5 = float(rng.uniform(0.012, 0.04)), float(rng.uniform(0, 2 * np.pi))
            near_border = np.minimum(
                np.minimum(xs, (SIZE - 1) - xs),
                np.minimum(ys, (SIZE - 1) - ys),
            )
            border_keep = np.clip((near_border - 10.0) / 10.0, 0.0, 1.0)
            # Add chiseled stone edge micro-knapping along contour
            chip_mod = (grain_fbm[y0:y1, x0:x1] - 0.5) * 0.045 * border_keep
            warp = 1.0 + (a2 * np.cos(2 * phi + p2) + a3 * np.cos(3 * phi + p3) + a5 * np.cos(5 * phi + p5)) * border_keep + chip_mod
            d_norm = (d_sq / warp) * np.where(near_border < 8.5, 2.0, 1.0)

            # Chiseled bevel + broad walkable flattened cobble crown with slight pillow & cleave
            edge_dist_px = (1.0 - d_norm) * min(rx, ry)
            in_stone = edge_dist_px > 0.0
            if not np.any(in_stone):
                continue

            prof = _smoothstep(0.0, 18.0, edge_dist_px) * (0.84 + 0.16 * _smoothstep(18.0, 64.0, edge_dist_px))
            ox = int(rng.integers(0, SIZE))
            oy = int(rng.integers(0, SIZE))
            rot_k = int(rng.integers(0, 4))
            iy_l = np.arange(y0, y1, dtype=np.int32)[:, None]
            ix_l = np.arange(x0, x1, dtype=np.int32)[None, :]
            if rot_k == 0:
                sy = (iy_l + oy) % SIZE
                sx = (ix_l + ox) % SIZE
            elif rot_k == 1:
                sy = (ix_l + oy) % SIZE
                sx = (SIZE - 1 - (iy_l + ox) % SIZE)
            elif rot_k == 2:
                sy = (SIZE - 1 - (iy_l + oy) % SIZE)
                sx = (SIZE - 1 - (ix_l + ox) % SIZE)
            else:
                sy = (SIZE - 1 - (ix_l + oy) % SIZE)
                sx = (iy_l + ox) % SIZE

            relief = (0.72 * grain_fbm[sy, sx] + 0.28 * grit_fbm[sy, sx] - 0.5) * 0.28
            h_loc = prof * (2.8 + relief * prof)

            # Warm basalt-grey / taupe stone albedo matching T_cobblestone_01_BaseColor
            val_tint = float(rng.uniform(0.86, 1.16))
            warm_tint = float(rng.uniform(-0.02, 0.025))
            c_bc = stone_donor_bc[sy, sx].copy()
            c_bc[..., 0] = np.clip(c_bc[..., 0] * val_tint * 1.12 + warm_tint, 0.14, 0.72)
            c_bc[..., 1] = np.clip(c_bc[..., 1] * val_tint * 1.10, 0.13, 0.68)
            c_bc[..., 2] = np.clip(c_bc[..., 2] * val_tint * 1.04 - warm_tint, 0.11, 0.62)
            crown_rim = np.clip(1.0 - np.abs(edge_dist_px - 16.0) / 12.0, 0.0, 1.0) * 0.07
            c_bc = np.clip(c_bc * (0.85 + 0.15 * prof[:, :, None] + crown_rim[:, :, None]), 0.10, 0.75)

            c_n = stone_donor_n[sy, sx].copy()
            if rot_k == 1:
                nx_o, ny_o = c_n[..., 0].copy(), c_n[..., 1].copy()
                c_n[..., 0] = ny_o
                c_n[..., 1] = 1.0 - nx_o
            elif rot_k == 2:
                c_n[..., 0] = 1.0 - c_n[..., 0]
                c_n[..., 1] = 1.0 - c_n[..., 1]
            elif rot_k == 3:
                nx_o, ny_o = c_n[..., 0].copy(), c_n[..., 1].copy()
                c_n[..., 0] = 1.0 - ny_o
                c_n[..., 1] = nx_o

            c_r = np.clip(stone_donor_rough[sy, sx] * (1.05 - 0.14 * prof) + float(rng.uniform(-0.04, 0.04)), 0.54, 0.90)
            c_ao = np.clip(0.50 + 0.50 * prof, 0.44, 1.0)

            s_alpha = _smoothstep(0.0, 5.0, edge_dist_px)
            w_patch = in_stone & (s_alpha > stone_mask[y0:y1, x0:x1])
            stone_height[y0:y1, x0:x1] = np.where(in_stone, np.maximum(stone_height[y0:y1, x0:x1], h_loc), stone_height[y0:y1, x0:x1])
            stone_mask[y0:y1, x0:x1] = np.where(w_patch, s_alpha, stone_mask[y0:y1, x0:x1])
            stone_bc_accum[y0:y1, x0:x1] = np.where(w_patch[:, :, None], c_bc, stone_bc_accum[y0:y1, x0:x1])
            stone_n_accum[y0:y1, x0:x1] = np.where(w_patch[:, :, None], c_n, stone_n_accum[y0:y1, x0:x1])
            stone_rough_accum[y0:y1, x0:x1] = np.where(w_patch, c_r, stone_rough_accum[y0:y1, x0:x1])
            stone_ao_accum[y0:y1, x0:x1] = np.where(w_patch, c_ao, stone_ao_accum[y0:y1, x0:x1])

    # D4-symmetric narrow 3px outer seam match with IDENTICAL shaded mortar luminance & height (zero visible seam line!)
    yy_i, xx_i = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    outer_d = np.minimum(np.minimum(xx_i, (SIZE - 1) - xx_i), np.minimum(yy_i, (SIZE - 1) - yy_i))
    border_t = _smoothstep(0.5, 4.0, outer_d)

    # Fresh bright-olive clover moss tufts nestled tightly into shaded stone crevices
    crevice_raw = (1.0 - stone_mask) * _smoothstep(1.0, 0.25, stone_height)
    moss_mask = np.clip((moss_fbm - 0.52) * 3.4 * crevice_raw * border_t, 0.0, 0.85)
    moss_col = np.array([0.23, 0.34, 0.08], dtype=np.float32)[None, None, :] * (0.76 + 0.48 * grit_fbm[:, :, None])

    border_mortar_col = mortar_bc.mean(axis=(0, 1))[None, None, :]
    bed_bc = border_mortar_col * (1.0 - border_t[:, :, None]) + mortar_bc * border_t[:, :, None]
    bed_bc = bed_bc * (1.0 - moss_mask[:, :, None]) + moss_col * moss_mask[:, :, None]

    # Blend mortar grit height toward its mean (NOT 0.0) on the 3px border so NormalDX has ZERO ridge!
    grit_mean = float(grit_fbm.mean())
    grit_border_safe = grit_mean * (1.0 - border_t) + grit_fbm * border_t
    total_h = stone_height + grit_border_safe * 0.24 * (1.0 - stone_mask) + moss_mask * 0.16
    dom_n = _height_to_normal_dx(total_h, strength=3.6)

    flat_n = np.array([0.5, 0.5, 1.0], dtype=np.float32)[None, None, :]
    bed_n = flat_n * (1.0 - border_t[:, :, None]) + mortar_n * border_t[:, :, None]
    micro_n = bed_n * (1.0 - stone_mask[:, :, None]) + stone_n_accum * stone_mask[:, :, None]
    ndx = _blend_normals_dx(micro_n, dom_n, weight=0.95)

    bc = bed_bc * (1.0 - stone_mask[:, :, None]) + stone_bc_accum * stone_mask[:, :, None]
    # Apply crevice_shadow uniformly across the entire mortar bed including the 3px border (no bright seam line!)
    crevice_shadow = np.clip(0.76 + 0.24 * np.maximum(stone_mask, 1.0 - crevice_raw * 0.7), 0.68, 1.0)
    bc = np.clip(bc * crevice_shadow[:, :, None], 0.06, 0.82)

    ao_mean = float(np.clip(0.42 + 0.22 * grit_mean, 0.36, 0.72))
    bed_ao = ao_mean * (1.0 - border_t) + np.clip(0.42 + 0.22 * grit_fbm, 0.36, 0.72) * border_t
    ao = np.clip(bed_ao * (1.0 - stone_mask) + stone_ao_accum * stone_mask, 0.32, 1.0)
    rough_mean = float(np.clip(0.86 + (0.5 - grit_mean) * 0.08, 0.82, 0.96))
    bed_rough = rough_mean * (1.0 - border_t) + np.clip(0.86 + 0.08 * moss_mask + (0.5 - grit_fbm) * 0.08, 0.82, 0.96) * border_t
    rough = np.clip(bed_rough * (1.0 - stone_mask) + stone_rough_accum * stone_mask, 0.50, 0.96)
    orm = np.stack([ao, rough, np.zeros((SIZE, SIZE), dtype=np.float32)], axis=-1)

    _save_triplet(CUSTOM / "cobble_foundation", "T_FF_CobbleFoundation", bc, ndx, orm)


def _generate_riveted_iron_deck() -> None:
    plate_bc = _load_rgb(UE_READY / "metal_plate" / "T_metal_plate_BaseColor.png")
    plate_n = _load_rgb(UE_READY / "metal_plate" / "T_metal_plate_NormalDX.png")
    plate_orm = _load_rgb(UE_READY / "metal_plate" / "T_metal_plate_ORM.png")

    iron_bc = _load_rgb(CUSTOM / "wrought_iron" / "T_FF_WroughtIron_BaseColor.png")
    iron_n = _load_rgb(CUSTOM / "wrought_iron" / "T_FF_WroughtIron_NormalDX.png")
    iron_orm = _load_rgb(CUSTOM / "wrought_iron" / "T_FF_WroughtIron_ORM.png")

    y_idx = np.arange(SIZE, dtype=np.int32)
    x_idx = np.arange(SIZE, dtype=np.int32)
    yy, xx = np.meshgrid(y_idx, x_idx, indexing="ij")

    # Convert greenish industrial diamond plate into dark forged charcoal wrought-iron decking
    luma = 0.299 * plate_bc[..., 0] + 0.587 * plate_bc[..., 1] + 0.114 * plate_bc[..., 2]
    rust_patina = np.clip((plate_bc[..., 0] - plate_bc[..., 1]) * 3.0 + (1.0 - plate_orm[..., 2]) * 0.25, 0.0, 0.35)
    tread_boost = np.clip((0.18 - luma) * 2.2, 0.0, 1.0)
    dark_forge = np.stack([luma * 0.92 + 0.04, luma * 0.84 + 0.036, luma * 0.86 + 0.04], axis=-1)
    dark_forge = dark_forge * (1.0 - 0.30 * tread_boost[:, :, None]) + iron_bc * (0.28 + 0.22 * tread_boost[:, :, None])
    dark_forge[..., 0] = np.clip(dark_forge[..., 0] + rust_patina * 0.06, 0.0, 0.55)
    dark_forge[..., 1] = np.clip(dark_forge[..., 1] + rust_patina * 0.02, 0.0, 0.50)

    # 4x4 floor-plate seams (512px grid) + corner forged dome rivets
    tile = 512
    d_x = _periodic_coord_dist((xx % tile).astype(np.float32), 0.0, float(tile))
    d_y = _periodic_coord_dist((yy % tile).astype(np.float32), 0.0, float(tile))
    d_edge = np.minimum(d_x, d_y)

    bevel = _smoothstep(2.5, 9.5, d_edge)
    height = bevel * 2.4
    rivet_mask = np.zeros((SIZE, SIZE), dtype=np.float32)
    halo_ao = np.ones((SIZE, SIZE), dtype=np.float32)

    centers = []
    for gy in range(0, SIZE, tile):
        for gx in range(0, SIZE, tile):
            for ox in (32.0, tile - 32.0):
                for oy in (32.0, tile - 32.0):
                    centers.append(((gx + ox) % SIZE, (gy + oy) % SIZE))
            for mid in (160.0, 352.0):
                centers.append(((gx + mid) % SIZE, (gy + 26.0) % SIZE))
                centers.append(((gx + mid) % SIZE, (gy + tile - 26.0) % SIZE))
                centers.append(((gx + 26.0) % SIZE, (gy + mid) % SIZE))
                centers.append(((gx + tile - 26.0) % SIZE, (gy + mid) % SIZE))

    _add_domed_rivets(height, rivet_mask, halo_ao, centers, radius=11.0, dome_height=2.2)

    overlay_n = _height_to_normal_dx(height, strength=1.15)
    base_n = _blend_normals_dx(plate_n, iron_n, weight=0.25)
    ndx = _blend_normals_dx(base_n, overlay_n, weight=1.0)

    rivet_bc = np.clip(iron_bc * 1.18, 0.14, 0.36)
    bc = dark_forge * (0.72 + 0.28 * bevel[:, :, None])
    bc = bc * (1.0 - rivet_mask[:, :, None]) + rivet_bc * rivet_mask[:, :, None]
    bc *= (0.75 + 0.25 * halo_ao[:, :, None])

    orm = np.empty((SIZE, SIZE, 3), dtype=np.float32)
    orm[..., 0] = np.clip(plate_orm[..., 0] * (0.55 + 0.45 * bevel) * halo_ao, 0.38, 1.0)
    raw_rough = np.clip(plate_orm[..., 1] * 0.72 + iron_orm[..., 1] * 0.28, 0.34, 0.68)
    orm[..., 1] = np.clip(raw_rough * (1.0 - 0.22 * rivet_mask) + (1.0 - bevel) * 0.15, 0.30, 0.78)
    orm[..., 2] = np.clip(0.84 + 0.10 * rivet_mask - (1.0 - bevel) * 0.18, 0.62, 0.94)

    _save_triplet(CUSTOM / "riveted_iron_deck", "T_FF_RivetedIronDeck", bc, ndx, orm)


def _generate_iron_bastion_wall() -> None:
    steel_bc = _load_rgb(UE_READY / "Metal047B" / "T_Metal047B_BaseColor.png")
    steel_n = _load_rgb(UE_READY / "Metal047B" / "T_Metal047B_NormalDX.png")
    steel_orm = _load_rgb(UE_READY / "Metal047B" / "T_Metal047B_ORM.png")

    iron_bc = _load_rgb(CUSTOM / "wrought_iron" / "T_FF_WroughtIron_BaseColor.png")
    iron_n = _load_rgb(CUSTOM / "wrought_iron" / "T_FF_WroughtIron_NormalDX.png")
    iron_orm = _load_rgb(CUSTOM / "wrought_iron" / "T_FF_WroughtIron_ORM.png")

    y_idx = np.arange(SIZE, dtype=np.int32)
    x_idx = np.arange(SIZE, dtype=np.int32)
    yy, xx = np.meshgrid(y_idx, x_idx, indexing="ij")

    # 4 horizontal overlapping fortress iron strakes (each 512px tall) with staggered vertical seams (1024px wide)
    strake_h = 512
    bay_w = 1024
    row = yy // strake_h  # 0..3
    x_stagger = (xx + (row % 2) * (bay_w // 2)) % SIZE
    col = x_stagger // bay_w  # 0..1

    # Blend Metal047B brushed steel armor with wrought-iron dark forge patina per plate
    tone_lut = np.array([[0.94, 1.03], [1.02, 0.92], [0.96, 1.04], [1.03, 0.95]], dtype=np.float32)
    sx = (xx + row * 311 + col * 523) % SIZE
    sy = (yy + row * 419 + col * 277) % SIZE

    plate = steel_bc[sy, sx] * 0.56 + iron_bc[sy, sx] * 0.44
    plate *= tone_lut[row, col][:, :, None] * 0.92
    # Subtle soot shading near bottom of each horizontal strake
    y_local = (yy % strake_h).astype(np.float32) / float(strake_h)
    plate *= (0.90 + 0.14 * y_local[:, :, None])

    # Horizontal lap-strake height: gradual ramp down across strake so top edge steps out cleanly over lower strake
    d_y = _periodic_coord_dist((yy % strake_h).astype(np.float32), 0.0, float(strake_h))
    d_x = _periodic_coord_dist((x_stagger % bay_w).astype(np.float32), 0.0, float(bay_w))
    d_seam = np.minimum(d_x, d_y)

    bevel = _smoothstep(2.5, 9.5, d_seam)
    # Raised vertical & horizontal riveted armor strap borders along strake edges
    strap_band = _smoothstep(8.0, 12.0, d_y) * (1.0 - _smoothstep(54.0, 62.0, d_y))
    height = bevel * 2.4 + strap_band * 1.4

    rivet_mask = np.zeros((SIZE, SIZE), dtype=np.float32)
    halo_ao = np.ones((SIZE, SIZE), dtype=np.float32)
    centers = []
    for r_i in range(4):
        y0 = r_i * strake_h
        offset_x = (r_i % 2) * (bay_w // 2)
        # Rivet rows along lower strake overlap band
        for rx in range(64, SIZE, 128):
            centers.append((float((rx + offset_x) % SIZE), float((y0 + 34) % SIZE)))
            centers.append((float((rx + offset_x) % SIZE), float((y0 + strake_h - 34) % SIZE)))
        # Twin rivet columns flanking vertical seams
        for b_i in range(2):
            vx = (b_i * bay_w + offset_x) % SIZE
            for ry in range(88, strake_h - 40, 108):
                centers.append((float((vx - 26) % SIZE), float(y0 + ry)))
                centers.append((float((vx + 26) % SIZE), float(y0 + ry)))

    _add_domed_rivets(height, rivet_mask, halo_ao, centers, radius=11.0, dome_height=2.2)

    base_n = _blend_normals_dx(steel_n[sy, sx], iron_n[sy, sx], weight=0.45)
    ndx = _blend_normals_dx(base_n, _height_to_normal_dx(height, strength=1.15), weight=1.0)

    bc = plate * (0.68 + 0.32 * bevel[:, :, None])
    bc = np.where(strap_band[:, :, None] > 0.1, bc * 0.90, bc)
    rivet_col = np.clip(iron_bc * 1.24, 0.16, 0.38)
    bc = bc * (1.0 - rivet_mask[:, :, None]) + rivet_col * rivet_mask[:, :, None]
    bc *= (0.72 + 0.28 * halo_ao[:, :, None])

    orm = np.empty((SIZE, SIZE, 3), dtype=np.float32)
    orm[..., 0] = np.clip((0.50 + 0.50 * bevel) * halo_ao, 0.36, 1.0)
    base_rough = np.clip(steel_orm[sy, sx, 1] * 0.65 + iron_orm[sy, sx, 1] * 0.35, 0.38, 0.68)
    orm[..., 1] = np.clip(base_rough * (1.0 - 0.18 * rivet_mask) + (1.0 - bevel) * 0.16, 0.32, 0.80)
    orm[..., 2] = np.clip(0.84 + 0.08 * rivet_mask - (1.0 - bevel) * 0.20, 0.64, 0.94)

    _save_triplet(CUSTOM / "iron_bastion_wall", "T_FF_IronBastionWall", bc, ndx, orm)


def _generate_patina_copper_roof() -> None:
    cop_bc = _load_rgb(UE_READY / "Metal035" / "T_Metal035_BaseColor.png")
    cop_n = _load_rgb(UE_READY / "Metal035" / "T_Metal035_NormalDX.png")
    cop_orm = _load_rgb(UE_READY / "Metal035" / "T_Metal035_ORM.png")

    y_idx = np.arange(SIZE, dtype=np.int32)
    x_idx = np.arange(SIZE, dtype=np.int32)
    yy, xx = np.meshgrid(y_idx, x_idx, indexing="ij")

    # Verified on SM_Roof_Steel_01..04.glb:
    #   U (X axis) runs along the roof SLOPE, V (Y axis) runs along the EAVE.
    # Therefore standing-seam ribs spaced every 128px along Y (running along X) run cleanly down-slope!
    pan_w = 128
    pan_idx = yy // pan_w  # 0..15 across eave

    # Staggered lock-seam joints across slope (spacing 512px along X)
    joint_offsets = [(p * 193) % 512 for p in range(16)]
    joint_off_grid = np.array(joint_offsets, dtype=np.float32)[pan_idx]
    d_x_joint = _periodic_coord_dist((xx.astype(np.float32) - joint_off_grid) % 512.0, 0.0, 512.0)

    # Standing-seam rib profile along Y modulo 128px
    d_y_rib = _periodic_coord_dist((yy % pan_w).astype(np.float32), 0.0, float(pan_w))
    rib_raise = 1.0 - _smoothstep(3.5, 11.5, d_y_rib)
    rib_crease = 1.0 - _smoothstep(1.0, 4.0, d_y_rib)
    lock_joint = 1.0 - _smoothstep(2.0, 7.5, d_x_joint)

    height = rib_raise * 3.8 - rib_crease * 0.8 - lock_joint * 1.4
    seam_n = _height_to_normal_dx(height, strength=1.25)
    ndx = _blend_normals_dx(cop_n, seam_n, weight=1.0)

    # Organic low-frequency verdigris patina mask pooling beside standing seams & transverse lock cleats
    px = xx.astype(np.float32) * (2.0 * np.pi / SIZE)
    py = yy.astype(np.float32) * (2.0 * np.pi / SIZE)
    patina_noise = (
        0.50
        + 0.24 * np.sin(px * 2.0 + py * 3.0 + 0.4)
        + 0.16 * np.cos(px * 5.0 - py * 2.0 + 1.1)
        + 0.10 * np.sin(px * 7.0 + py * 6.0 - 0.7)
    )
    pan_tone = 0.90 + 0.16 * np.sin(pan_idx.astype(np.float32) * 2.3 + 0.5)
    edge_patina = np.clip(1.0 - _smoothstep(6.0, 40.0, d_y_rib), 0.0, 1.0)
    joint_patina = np.clip(1.0 - _smoothstep(4.0, 32.0, d_x_joint), 0.0, 1.0)
    patina_mask = np.clip(0.32 * patina_noise + 0.46 * edge_patina * patina_noise + 0.28 * joint_patina, 0.0, 0.88)

    # Rich burnished copper blended toward authentic oxidized verdigris teal
    copper_rgb = np.empty_like(cop_bc)
    copper_rgb[..., 0] = np.clip(cop_bc[..., 0] * 1.16 * pan_tone, 0.22, 0.78)
    copper_rgb[..., 1] = np.clip(cop_bc[..., 1] * 0.96 * pan_tone, 0.12, 0.50)
    copper_rgb[..., 2] = np.clip(cop_bc[..., 2] * 0.82 * pan_tone, 0.07, 0.32)

    verdigris_rgb = np.array([0.19, 0.44, 0.37], dtype=np.float32)[None, None, :]
    verdigris_rgb = verdigris_rgb * (0.82 + 0.28 * patina_noise[:, :, None])

    bc = copper_rgb * (1.0 - patina_mask[:, :, None]) + verdigris_rgb * patina_mask[:, :, None]
    # Bright burnished ridge crest & dark lock-seam crease
    bc = bc * (1.0 + 0.18 * rib_raise[:, :, None] * (1.0 - 0.65 * patina_mask[:, :, None]))
    bc *= 1.0 - 0.32 * np.maximum(rib_crease, lock_joint * 0.7)[:, :, None]

    orm = np.empty_like(cop_orm)
    orm[..., 0] = np.clip(1.0 - 0.40 * np.maximum(rib_crease, lock_joint), 0.45, 1.0)
    orm[..., 1] = np.clip(0.28 + 0.12 * cop_orm[..., 1] + 0.42 * patina_mask + 0.12 * lock_joint, 0.28, 0.78)
    orm[..., 2] = np.clip(0.86 * (1.0 - 0.78 * patina_mask), 0.14, 0.92)

    _save_triplet(CUSTOM / "patina_copper_roof", "T_FF_PatinaCopperRoof", bc, ndx, orm)


def main() -> int:
    _generate_polished_marble()
    _generate_cobble_foundation()
    _generate_riveted_iron_deck()
    _generate_iron_bastion_wall()
    _generate_patina_copper_roof()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
