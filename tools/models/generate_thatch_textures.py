#!/usr/bin/env python3
"""
Generate seamlessly tiling 2048x2048 combed reed/straw thatched roof PBR textures (`M_FF_ThatchedStraw`).

Orientation contract:
  - Image top (row 0 / Blender V=1) = UP-SLOPE (ridge side)
  - Image bottom (row H-1 / Blender V=0) = DOWN-SLOPE (eave overhang side)
  - Reeds and combed straw bundles run strictly down-slope (vertical in image),
    organized into undulating overlapping courses casting deep eave shadows down-slope.
  - Normal map is DirectX (-Y green channel down).

Outputs to assets/textures/custom/thatched_straw/:
  - T_FF_ThatchedStraw_BaseColor.png (sRGB RGB)
  - T_FF_ThatchedStraw_NormalDX.png  (DirectX -Y normal RGB)
  - T_FF_ThatchedStraw_ORM.png       (Linear RGB: R=AO, G=Roughness, B=Metallic=0)

Run:
  .venv/bin/python tools/models/generate_thatch_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "thatched_straw"
SIZE = 2048


def _periodic_fbm(size: int, seed: int, octaves: list[tuple[float, float, float]]) -> np.ndarray:
    """Anisotropic periodic Gaussian-filtered FBM normalized around [0, 1].
    Each octave tuple is (cutoff_x, cutoff_y, weight).
    """
    rng = np.random.default_rng(seed)
    yy = np.fft.fftfreq(size)[:, None] * size
    xx = np.fft.fftfreq(size)[None, :] * size
    total = np.zeros((size, size), dtype=np.float32)
    amp_sum = 0.0
    for cx, cy, w in octaves:
        white = rng.standard_normal((size, size))
        spec = np.fft.fft2(white)
        filt = np.exp(-0.5 * ((xx / float(cx)) ** 2 + (yy / float(cy)) ** 2))
        band = np.fft.ifft2(spec * filt).real.astype(np.float32)
        band -= band.mean()
        std = float(band.std()) + 1e-8
        total += (band / std) * float(w)
        amp_sum += float(w)
    total /= max(amp_sum, 1e-6)
    return np.clip(0.5 + 0.19 * total, 0.0, 1.0)


def _periodic_1d(n: int, seed: int, harmonics: list[tuple[int, float]]) -> np.ndarray:
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False, dtype=np.float32)
    out = np.zeros(n, dtype=np.float32)
    for freq, amp in harmonics:
        ph = float(rng.uniform(0.0, 2.0 * np.pi))
        out += float(amp) * np.sin(float(freq) * x + ph)
    return out


def _height_to_normal_dx(height: np.ndarray, strength: float) -> np.ndarray:
    dh_dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dh_dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    nx = -dh_dx * strength
    ny = -dh_dy * strength
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2026)

    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    x_norm = xx / float(SIZE)
    y_norm = yy / float(SIZE)

    # 1. Domain-warped combed reed bundle coordinate across X so stalks sway gently down-slope
    sway = (
        6.0 * np.sin(2.0 * np.pi * (y_norm * 3.0 + x_norm * 2.0))
        + 3.5 * np.cos(2.0 * np.pi * (y_norm * 7.0 - x_norm * 5.0))
    )
    stalk_warp = (_periodic_fbm(SIZE, seed=3101, octaves=[(28.0, 4.0, 0.6), (72.0, 9.0, 0.4)]) - 0.5) * 28.0
    x_warped = (xx + sway + stalk_warp) % float(SIZE)

    # Fine combed cylindrical reed stalks (high X frequency, low Y frequency -> vertical straw direction)
    reeds_fine = _periodic_fbm(
        SIZE,
        seed=3102,
        octaves=[
            (320.0, 18.0, 0.46),
            (190.0, 11.0, 0.34),
            (460.0, 28.0, 0.20),
        ],
    )
    # Re-sample fine reeds along warped X coordinate (nearest/linear blend modulo SIZE)
    x_idx0 = np.floor(x_warped).astype(np.int32) % SIZE
    x_idx1 = (x_idx0 + 1) % SIZE
    x_frac = (x_warped - np.floor(x_warped)).astype(np.float32)
    iy_int = yy.astype(np.int32)
    reeds_w = reeds_fine[iy_int, x_idx0] * (1.0 - x_frac) + reeds_fine[iy_int, x_idx1] * x_frac

    # Rounded reed ridge profile: abs derivative highlights stalk separation crevices vs cylindrical crests
    stalk_profile = np.power(np.clip(reeds_w, 0.05, 0.98), 0.72)

    # 2. Bundle clumps (~22 px wide) & macro weathering variation (sun-bleached vs amber vs shadowed bundles)
    bundles = _periodic_fbm(SIZE, seed=3103, octaves=[(48.0, 4.0, 0.55), (16.0, 2.5, 0.45)])
    macro_tone = _periodic_fbm(SIZE, seed=3104, octaves=[(6.0, 4.0, 0.55), (16.0, 10.0, 0.45)])

    # 3. 4 Undulating Shingle Thatch Courses running horizontally across X, overlapping down-slope (+Y)
    # Course edge modulation uses organic bundle-scalloped waves + individual stalk cut serration
    n_courses = 4
    course_h = float(SIZE) / float(n_courses)  # 512 px per course

    # High-frequency stalk serration along course edge
    serrate_1d = _periodic_1d(
        SIZE,
        seed=3105,
        harmonics=[(3, 14.0), (7, 9.0), (14, 6.0), (29, 4.5), (61, 3.0), (137, 2.5), (271, 2.0)],
    )
    # Different course wave shapes for each of the 4 courses (wraps cleanly around X)
    course_waves = [
        _periodic_1d(SIZE, seed=3200 + i, harmonics=[(2, 16.0), (5, 11.0), (11, 7.0), (23, 4.5), (97, 3.2), (211, 2.5)])
        + 0.45 * np.roll(serrate_1d, i * 313)
        for i in range(n_courses)
    ]

    # Map every pixel to distance below nearest undulating course boundary above it
    # Evaluate all periodic course boundaries modulo SIZE
    ix_arr = np.arange(SIZE, dtype=np.int32)[None, :]
    course_ramp = np.zeros((SIZE, SIZE), dtype=np.float32)
    step_drop = np.zeros((SIZE, SIZE), dtype=np.float32)
    under_shadow = np.zeros((SIZE, SIZE), dtype=np.float32)

    # For clean modular overlap, compute local wrapped phase in [0, course_h) relative to shifted wave field
    wave_blend = np.zeros((SIZE, SIZE), dtype=np.float32)
    for c in range(n_courses):
        cy_base = (c + 1) * course_h
        dy_wrap = ((yy - cy_base + SIZE * 0.5) % SIZE) - SIZE * 0.5
        w_course = np.exp(-0.5 * (dy_wrap / (course_h * 0.45)) ** 2)
        wave_blend += w_course * np.broadcast_to(course_waves[c][None, :], (SIZE, SIZE))
    # Add fine stalk noise into course cut edge
    edge_jitter = wave_blend + (reeds_w - 0.5) * 14.0 + (bundles - 0.5) * 18.0
    y_course_local = (yy - edge_jitter) % course_h  # 0 just BELOW step (tucked), course_h just ABOVE step (proud lip)

    # Asymmetric sawtooth height across each course:
    # - 0..22 px: crisp drop-off lip from proud upper course down into lower tucked layer
    # - 22..512 px: gentle downward shingle bevel rising from tucked top (0.18) to proud lower butt edge (1.0)
    tuck_zone = 22.0
    in_lip = y_course_local < tuck_zone
    saw_h = np.where(
        in_lip,
        1.0 - 0.84 * np.sin(0.5 * np.pi * (y_course_local / tuck_zone)),
        0.16 + 0.84 * np.power(np.maximum(y_course_local - tuck_zone, 0.0) / (course_h - tuck_zone), 0.85),
    )

    # Deep contact shadow tucked right below the upper course's cut overhang (y_course_local in [0..56])
    under_shadow = np.exp(-y_course_local / 26.0) * 0.62
    # Brighter dry straw highlight near exposed butt-end tips (y_course_local near course_h)
    butt_fade = np.clip((y_course_local - (course_h - 64.0)) / 64.0, 0.0, 1.0)

    # Also compute coarse course index for slight per-course organic tonal shift
    course_idx = (np.floor((yy - edge_jitter) / course_h).astype(np.int32)) % n_courses
    course_tint_lut = np.array([1.02, 0.96, 1.04, 0.98], dtype=np.float32)
    course_tint = course_tint_lut[course_idx]

    # Subtle reed node knots scattered thinly along stalks (no dark horizontal band stripe)
    sway_vis = np.zeros_like(y_course_local)

    # 4. Combine Heightfield for DirectX Normal Map
    height = (
        0.54 * saw_h
        + 0.34 * stalk_profile
        + 0.12 * bundles
    ).astype(np.float32)

    n_out = _height_to_normal_dx(height, strength=5.8)

    # 5. Color Palette (sRGB): rich golden wheat straw, honey amber, toasted oak shadow crevices
    # Base golden straw gradient driven by stalk ridge + bundle warmth + macro sun-bleaching
    dark_crevice = np.array([0.23, 0.165, 0.072], dtype=np.float32)  # deep honey-umber crevice
    mid_straw = np.array([0.58, 0.455, 0.215], dtype=np.float32)     # rich golden reed
    sun_wheat = np.array([0.82, 0.695, 0.385], dtype=np.float32)     # warm wheat highlight
    weathered_taupe = np.array([0.46, 0.39, 0.24], dtype=np.float32) # aged tan straw

    stalk_mix = np.clip(stalk_profile * 1.15 - 0.12, 0.0, 1.0)
    col_straw = (
        dark_crevice[None, None, :] * (1.0 - stalk_mix[:, :, None])
        + mid_straw[None, None, :] * stalk_mix[:, :, None]
    )
    hi_mask = np.clip((stalk_profile - 0.56) / 0.40 + butt_fade * 0.26, 0.0, 1.0)
    col_straw = col_straw * (1.0 - 0.65 * hi_mask[:, :, None]) + sun_wheat[None, None, :] * (0.65 * hi_mask[:, :, None])

    # Blend subtle weathered patches + warm/cool macro variation for natural zero-tiling feel
    weather_mask = np.clip((macro_tone - 0.48) * 1.4, 0.0, 0.45)
    col_straw = col_straw * (1.0 - weather_mask[:, :, None]) + weathered_taupe[None, None, :] * weather_mask[:, :, None]

    # Bundle-to-bundle brightness & warmth variation
    col_straw *= course_tint[:, :, None]
    col_straw *= (0.86 + 0.30 * bundles[:, :, None])

    # Subtle weathered sage-moss flecks tucked strictly into deep under-course damp shadows
    moss_noise = _periodic_fbm(SIZE, seed=3109, octaves=[(14.0, 14.0, 0.5), (42.0, 42.0, 0.5)])
    moss_mask = np.clip((under_shadow - 0.28) * 2.2, 0.0, 1.0) * np.clip((moss_noise - 0.62) * 3.5, 0.0, 0.45)
    moss_col = np.array([0.24, 0.28, 0.13], dtype=np.float32)
    col_straw = col_straw * (1.0 - moss_mask[:, :, None]) + moss_col[None, None, :] * moss_mask[:, :, None]

    # Under-course overhang cast shadow
    col_straw *= (1.0 - under_shadow[:, :, None])
    bc_out = np.clip(col_straw, 0.04, 0.90)

    # 6. ORM Packing (R=AO, G=Roughness, B=Metallic=0)
    ao = np.clip(
        0.46 + 0.52 * np.clip(stalk_profile * 0.65 + (1.0 - under_shadow) * 0.40, 0.0, 1.0),
        0.24,
        0.98,
    )
    rough = np.clip(
        0.80 + 0.15 * (1.0 - stalk_profile) + 0.08 * under_shadow - 0.05 * hi_mask,
        0.74,
        0.97,
    )
    metal = np.zeros((SIZE, SIZE), dtype=np.float32)
    orm_out = np.stack([ao, rough, metal], axis=-1)

    bc_u8 = (np.clip(bc_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    n_u8 = (np.clip(n_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)
    orm_u8 = (np.clip(orm_out, 0.0, 1.0) * 255.0).round().astype(np.uint8)

    Image.fromarray(bc_u8, "RGB").save(OUT_DIR / "T_FF_ThatchedStraw_BaseColor.png", optimize=True)
    Image.fromarray(n_u8, "RGB").save(OUT_DIR / "T_FF_ThatchedStraw_NormalDX.png", optimize=True)
    Image.fromarray(orm_u8, "RGB").save(OUT_DIR / "T_FF_ThatchedStraw_ORM.png", optimize=True)

    row_diff = float(np.mean(np.abs(bc_out[0] - bc_out[-1])))
    col_diff = float(np.mean(np.abs(bc_out[:, 0] - bc_out[:, -1])))
    print(
        f"[OK] Generated 2048x2048 ThatchedStraw PBR set -> {OUT_DIR} "
        f"(wrap edge diff: row={row_diff:.4f}, col={col_diff:.4f}, "
        f"BC_mean={bc_out.mean():.3f}, Rough_mean={rough.mean():.3f}, AO_min={ao.min():.3f})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
