#!/usr/bin/env python3
"""
Generate seamless 2048x2048 PBR texture set for Tier 1 Timber Windmill linen sailcloth:
  assets/textures/custom/sail_canvas/T_FF_SailCanvas_{BaseColor,NormalDX,ORM}.png

Run:
  .venv/bin/python tools/models/generate_t1_windmill_textures.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from generate_t2_textures import (  # noqa: E402
    OUT_BASE,
    SIZE,
    _blend_normals_dx,
    _edge_diff,
    _height_to_normal_dx,
    _periodic_fbm,
    _save_rgb,
)


def generate_sail_canvas() -> None:
    out_dir = OUT_BASE / "sail_canvas"
    rng = np.random.default_rng(1427)

    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)

    # Woven warp (vertical) and weft (horizontal) linen yarn relief, strictly periodic on 2048
    warp_phase = 2.0 * np.pi * xx * 256.0 / float(SIZE)
    weft_phase = 2.0 * np.pi * yy * 256.0 / float(SIZE)
    slub_x = _periodic_fbm(SIZE, seed=301, octaves=[(16, 0.6), (48, 0.4)])
    slub_y = _periodic_fbm(SIZE, seed=302, octaves=[(16, 0.6), (48, 0.4)])
    warp = 0.5 + 0.5 * np.cos(warp_phase + (slub_x - 0.5) * 1.4)
    weft = 0.5 + 0.5 * np.cos(weft_phase + (slub_y - 0.5) * 1.4)

    # Basket-weave alternation so warp/weft visibly interlace without moire
    weave_height = 0.55 * warp * (0.65 + 0.35 * slub_x) + 0.45 * weft * (0.65 + 0.35 * slub_y)

    # Stitched sailcloth bolts: 4x4 grid (512 px panels) with subtle bolt tone variation
    n_panels = 4
    panel_px = SIZE // n_panels
    py_idx = (yy.astype(np.int32) // panel_px) % n_panels
    px_idx = (xx.astype(np.int32) // panel_px) % n_panels
    panel_tones = rng.uniform(0.955, 1.045, size=(n_panels, n_panels)).astype(np.float32)
    panel_tone = panel_tones[py_idx, px_idx]

    # Distance to nearest vertical / horizontal stitched seam
    dx_seam = np.minimum(xx % float(panel_px), float(panel_px) - (xx % float(panel_px)))
    dy_seam = np.minimum(yy % float(panel_px), float(panel_px) - (yy % float(panel_px)))

    # Rolled hem band (~18 px wide) and folded seam crease
    v_hem = np.clip(1.0 - dx_seam / 16.0, 0.0, 1.0)
    h_hem = np.clip(1.0 - dy_seam / 16.0, 0.0, 1.0)
    seam_band = np.maximum(v_hem, h_hem)
    seam_crease = np.exp(-((np.minimum(dx_seam, dy_seam)) / 2.8) ** 2)

    # Double running-stitch ticks flanking each hem seam (periodic along 2048)
    stitch_v = (
        np.exp(-((np.abs(dx_seam - 9.0)) / 1.4) ** 2)
        * np.clip(np.sin(2.0 * np.pi * yy / 16.0), 0.0, 1.0)
    )
    stitch_h = (
        np.exp(-((np.abs(dy_seam - 9.0)) / 1.4) ** 2)
        * np.clip(np.sin(2.0 * np.pi * xx / 16.0), 0.0, 1.0)
    )
    stitches = np.clip(np.maximum(stitch_v, stitch_h), 0.0, 1.0)

    # Gentle wind-weathered natural linen mottling + subtle seam darkening
    macro_mottle = _periodic_fbm(SIZE, seed=315, octaves=[(4, 0.55), (12, 0.30), (32, 0.15)])
    micro_mottle = _periodic_fbm(SIZE, seed=329, octaves=[(48, 0.60), (140, 0.40)])

    # Unbleached medieval linen palette (#D8C9AA .. #BCA680) in sRGB space
    linen_light = np.array([0.847, 0.788, 0.667], dtype=np.float32)  # #D8C9AA
    linen_mid = np.array([0.780, 0.706, 0.569], dtype=np.float32)
    linen_dark = np.array([0.737, 0.651, 0.502], dtype=np.float32)   # #BCA680

    t_blend = np.clip(0.50 * macro_mottle + 0.32 * micro_mottle + 0.18 * weave_height, 0.0, 1.0)
    bc = np.where(
        t_blend[:, :, None] < 0.5,
        linen_dark[None, None, :] * (1.0 - 2.0 * t_blend[:, :, None]) + linen_mid[None, None, :] * (2.0 * t_blend[:, :, None]),
        linen_mid[None, None, :] * (2.0 - 2.0 * t_blend[:, :, None]) + linen_light[None, None, :] * (2.0 * t_blend[:, :, None] - 1.0),
    )

    bc *= panel_tone[:, :, None]
    # Weathering slightly warms/darkens stitched hem overlaps; waxed twine stitches stand out crisply
    bc *= (1.0 - 0.09 * seam_band - 0.16 * seam_crease)[:, :, None]
    stitch_col = np.array([0.52, 0.43, 0.31], dtype=np.float32)
    bc = bc * (1.0 - 0.48 * stitches[:, :, None]) + stitch_col[None, None, :] * (0.48 * stitches[:, :, None])
    bc = np.clip(bc, 0.42, 0.88)

    # NormalDX: woven cloth micro-relief + raised hem & stitch profile
    cloth_n = _height_to_normal_dx(weave_height * 0.68 + micro_mottle * 0.32, strength=2.6)
    seam_height = 0.25 * seam_band - 0.52 * seam_crease + 0.38 * stitches
    seam_n = _height_to_normal_dx(seam_height, strength=4.2)
    ndx = _blend_normals_dx(cloth_n, seam_n, weight=0.85)

    # ORM: R=AO (0.78-1.0), G=Roughness (0.78-0.94 matte cloth), B=Metallic (0.0)
    ao = np.clip(0.97 - 0.14 * seam_crease - 0.07 * seam_band - 0.06 * (1.0 - weave_height) - 0.08 * stitches, 0.78, 1.0)
    rough = np.clip(0.84 + 0.07 * (1.0 - macro_mottle) + 0.04 * seam_band - 0.03 * weave_height, 0.78, 0.94)
    metal = np.zeros((SIZE, SIZE), dtype=np.float32)
    orm = np.stack([ao, rough, metal], axis=-1)

    _save_rgb(bc, out_dir / "T_FF_SailCanvas_BaseColor.png")
    _save_rgb(ndx, out_dir / "T_FF_SailCanvas_NormalDX.png")
    _save_rgb(orm, out_dir / "T_FF_SailCanvas_ORM.png")

    rd, cd = _edge_diff(bc)
    assert rd < 0.04 and cd < 0.04, f"SailCanvas wrap delta too high: row={rd:.4f}, col={cd:.4f}"
    print(f"[OK] SailCanvas (wrap row={rd:.4f}, col={cd:.4f}) -> {out_dir}")


if __name__ == "__main__":
    generate_sail_canvas()
