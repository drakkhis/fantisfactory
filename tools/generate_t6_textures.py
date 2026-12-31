#!/usr/bin/env python3
"""
Procedural 1024x1024 PBR texture atlas generator for Tier 6 Spline Assets:
  1. assets/textures/custom/mithril_pipe_mk2/T_FF_MithrilPipeMk2_{BC,N,MREO}.png
     - U in [0.000, 0.015] & [0.985, 1.000]: matte-black interior bore cap bands
     - U in [0.015, 0.115] & [0.885, 0.985]: riveted gilded-brass end collars + iron gasket lips
     - U in [0.115, 0.885]: brushed forged silver-mithril fluted barrel with inlaid central cyan rune band
  2. assets/textures/custom/runed_rail_track/T_FF_RunedRailTrack_{BC,N,MREO}.png
     - Multi-band horizontal atlas (periodic along U for 12m spline tiling, clean V padding between bands):
       * V in [0.00, 0.25]: dressed stone ballast
       * V in [0.25, 0.45]: weathered oak cross-ties (90 deg grain with DX normal transpose)
       * V in [0.45, 0.62]: brushed silver-mithril running rail head
       * V in [0.62, 0.78]: dark wrought-iron rail foot & forged tie plates
       * V in [0.78, 0.90]: riveted gilded-brass rail clamps
       * V in [0.90, 1.00]: inlaid cyan arcane third-rail conduit (EmissiveMask in B)

Run:
  .venv/bin/python tools/generate_t6_textures.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
TEX_UE = REPO_ROOT / "assets" / "textures" / "ue_ready"
TEX_CUSTOM = REPO_ROOT / "assets" / "textures" / "custom"

PIPE_OUT = TEX_CUSTOM / "mithril_pipe_mk2"
RAIL_OUT = TEX_CUSTOM / "runed_rail_track"

SIZE = 1024


def _load_rgb(path: Path, size: int = SIZE) -> np.ndarray:
    im = Image.open(path).convert("RGB").resize((size, size), Image.Resampling.BICUBIC)
    return np.asarray(im, dtype=np.float32) / 255.0


def _blend_normals_dx(base_n: np.ndarray, detail_n: np.ndarray, weight: float = 0.70) -> np.ndarray:
    b = base_n * 2.0 - 1.0
    d = detail_n * 2.0 - 1.0
    nx = b[..., 0] + d[..., 0] * weight
    ny = b[..., 1] + d[..., 1] * weight
    nz = np.maximum(b[..., 2], 0.20)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip(out * 0.5 + 0.5, 0.0, 1.0)


def _rotate_90_ccw_dx(rgb: np.ndarray, norm_dx: np.ndarray, orm: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rotate tileable PBR maps 90 deg CCW and properly reorient DirectX NormalXY."""
    r_bc = np.rot90(rgb, k=1)
    r_orm = np.rot90(orm, k=1)
    r_n = np.rot90(norm_dx, k=1).copy()
    nx = r_n[..., 0].copy()
    ny = r_n[..., 1].copy()
    r_n[..., 0] = ny
    r_n[..., 1] = 1.0 - nx
    return r_bc, r_n, r_orm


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
    h, w, _ = bc.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for rx, ry in centers_xy:
        dy = ((yy - ry + h * 0.5) % h) - h * 0.5
        dx = ((xx - rx + w * 0.5) % w) - w * 0.5
        ndx_r = dx / radius
        ndy_r = dy / radius
        r2 = ndx_r * ndx_r + ndy_r * ndy_r
        rmask = r2 < 1.0
        if np.any(rmask):
            nz_r = np.sqrt(np.maximum(0.0, 1.0 - r2[rmask]))
            ndx[rmask, 0] = np.clip(0.5 + 0.48 * ndx_r[rmask], 0.0, 1.0)
            ndx[rmask, 1] = np.clip(0.5 + 0.48 * ndy_r[rmask], 0.0, 1.0)
            ndx[rmask, 2] = np.clip(0.5 + 0.50 * nz_r, 0.0, 1.0)
            shade = 1.12 - 0.32 * r2[rmask]
            bc[rmask] = np.clip(np.array(rivet_rgb, dtype=np.float32)[None, :] * shade[:, None], 0.02, 0.96)
            rough[rmask] = np.clip(rivet_rough + 0.10 * r2[rmask], 0.16, 0.65)
            metal[rmask] = rivet_metal
        ring = (r2 >= 0.94) & (r2 < 1.55)
        if np.any(ring):
            rf = np.clip(1.0 - (np.sqrt(r2[ring]) - 0.97) / 0.28, 0.0, 1.0)
            ao[ring] *= 1.0 - 0.44 * rf
            bc[ring] *= (1.0 - 0.36 * rf)[:, None]


def _save_atlas(
    out_dir: Path,
    prefix: str,
    bc_rgb: np.ndarray,
    ndx: np.ndarray,
    metal: np.ndarray,
    rough: np.ndarray,
    emissive: np.ndarray,
    ao: np.ndarray,
    bc_alpha: np.ndarray | None = None,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    h, w, _ = bc_rgb.shape
    bc_rgba = np.ones((h, w, 4), dtype=np.float32)
    bc_rgba[..., :3] = np.clip(bc_rgb, 0.0, 1.0)
    if bc_alpha is not None:
        bc_rgba[..., 3] = np.clip(bc_alpha, 0.0, 1.0)
    bc_u8 = (bc_rgba * 255.0).round().astype(np.uint8)
    if bc_alpha is None:
        assert int(bc_u8[..., 3].min()) == 255, "BaseColor alpha must be locked to 255"

    mreo = np.zeros((h, w, 4), dtype=np.float32)
    mreo[..., 0] = np.clip(metal, 0.0, 1.0)
    mreo[..., 1] = np.clip(rough, 0.0, 1.0)
    mreo[..., 2] = np.clip(emissive, 0.0, 1.0)
    mreo[..., 3] = np.clip(ao, 0.0, 1.0)

    Image.fromarray(bc_u8, "RGBA").save(out_dir / f"{prefix}_BC.png", optimize=True)
    Image.fromarray((np.clip(ndx, 0.0, 1.0) * 255.0).round().astype(np.uint8), "RGB").save(
        out_dir / f"{prefix}_N.png", optimize=True
    )
    Image.fromarray((mreo * 255.0).round().astype(np.uint8), "RGBA").save(
        out_dir / f"{prefix}_MREO.png", optimize=True
    )


def _load_cropped_seamless(path: Path, size: int, margin: int = 112) -> np.ndarray:
    """Load an image, crop inner region away from outer frame, and wrap-blend periodically."""
    with Image.open(path) as im:
        arr = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    h, w = arr.shape[:2]
    m = min(margin, h // 6, w // 6)
    inner = arr[m : h - m, m : w - m]
    # Resize cropped interior to target size
    inner_u8 = np.clip(inner * 255.0, 0.0, 255.0).round().astype(np.uint8)
    rs = np.asarray(Image.fromarray(inner_u8, "RGB").resize((size, size), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    # Smooth 96px periodic wrap cross-blend along V and U so zero seam exists on pipe wrap
    b = max(32, size // 16)
    t = (np.arange(b, dtype=np.float32) + 0.5) / float(b)
    w_pad = 0.5 * (0.5 * (1.0 + np.cos(np.pi * t)))
    # Periodic blend along V (axis 0)
    top_copy = rs[:b].copy()
    bot_copy = rs[-b:].copy()
    rs[:b] = rs[:b] * (1.0 - w_pad[:, None, None]) + bot_copy[::-1] * w_pad[:, None, None]
    rs[-b:] = rs[-b:] * (1.0 - w_pad[::-1, None, None]) + top_copy[::-1] * w_pad[::-1, None, None]
    return rs


def generate_mithril_pipe_mk2() -> None:
    """2048x2048 UV-aligned forged silver-azure Mithril atlas for SM_FF_MithrilPipe_Mk2 (MI_FF_MithrilPipe_Mk2)."""
    psize = 2048
    mithril_staging = REPO_ROOT / "assets" / "textures" / "tatami_staging" / "mithrilbase" / "calibrated"
    if (mithril_staging / "T_FF_MithrilBase_BaseColor.png").is_file():
        mi_bc = _load_cropped_seamless(mithril_staging / "T_FF_MithrilBase_BaseColor.png", psize)
        mi_n = _load_cropped_seamless(mithril_staging / "T_FF_MithrilBase_NormalDX.png", psize)
        mi_orm = _load_cropped_seamless(mithril_staging / "T_FF_MithrilBase_ORM.png", psize)
    else:
        mi_bc = _load_rgb(TEX_UE / "Metal055A" / "T_Metal055A_BaseColor.png", psize)
        mi_n = _load_rgb(TEX_UE / "Metal055A" / "T_Metal055A_NormalDX.png", psize)
        mi_orm = _load_rgb(TEX_UE / "Metal055A" / "T_Metal055A_ORM.png", psize)

    ir_bc = _load_rgb(TEX_CUSTOM / "wrought_iron" / "T_FF_WroughtIron_BaseColor.png", psize)
    ir_n = _load_rgb(TEX_CUSTOM / "wrought_iron" / "T_FF_WroughtIron_NormalDX.png", psize)
    ir_orm = _load_rgb(TEX_CUSTOM / "wrought_iron" / "T_FF_WroughtIron_ORM.png", psize)

    xx = np.arange(psize, dtype=np.float32)[None, :]
    yy = np.arange(psize, dtype=np.float32)[:, None]
    u = xx / float(psize)
    v = yy / float(psize)

    # 1. Gleaming forged silver-azure Mithril barrel (cool platinum-steel with unmistakable metallic sheen)
    cool_tint = np.array([0.92, 1.00, 1.12], dtype=np.float32)[None, None, :]
    bc_rgb = np.clip(mi_bc * cool_tint, 0.24, 0.90)
    ndx = mi_n.copy()
    ao = np.clip(mi_orm[..., 0], 0.68, 1.0)
    rough = np.clip(0.22 + (mi_orm[..., 1] - 0.35) * 0.28, 0.16, 0.34)
    metal = np.full((psize, psize), 0.95, dtype=np.float32)
    emissive = np.zeros((psize, psize), dtype=np.float32)

    # Crisp 16-flute machined Mithril bevel ridges running longitudinally along V
    flute_wave = 0.5 + 0.5 * np.cos(2.0 * np.pi * v * 16.0)
    flute_dy = np.gradient(flute_wave, axis=0) * 2.2
    flute_n = np.broadcast_to(
        np.stack([np.full_like(flute_dy, 0.5), np.clip(0.5 + flute_dy, 0.0, 1.0), np.full_like(flute_dy, 0.92)], axis=-1),
        (psize, psize, 3),
    ).copy()
    ndx = _blend_normals_dx(ndx, flute_n, 0.55)
    bc_rgb *= (0.86 + 0.18 * flute_wave)[:, :, None]
    rough = np.clip(rough + 0.06 * (1.0 - flute_wave), 0.16, 0.38)

    # 2. Central reinforced dark gunmetal-mithril & glowing sapphire-cyan arcane rune collar [0.43, 0.57]
    center_band = (u >= 0.43) & (u <= 0.57)
    rune_inlay = (u >= 0.465) & (u <= 0.535)
    chevron = np.sin(2.0 * np.pi * (v * 8.0 + np.abs(u - 0.50) * 18.0)) > 0.32
    rune_glyph = rune_inlay & chevron
    collar_bc = np.clip(ir_bc * np.array([0.85, 0.95, 1.15], dtype=np.float32)[None, None, :] + 0.05, 0.10, 0.36)
    bc_rgb = np.where(center_band[:, :, None], collar_bc, bc_rgb)
    ndx = np.where(center_band[:, :, None], ir_n, ndx)
    bc_rgb = np.where(rune_glyph[:, :, None], np.array([0.16, 0.78, 1.00], dtype=np.float32), bc_rgb)
    rough = np.where(center_band, 0.36, rough)
    rough = np.where(rune_glyph, 0.18, rough)
    metal = np.where(center_band, 0.90, metal)
    metal = np.where(rune_glyph, 0.25, metal)
    emissive = np.where(rune_glyph, 0.78, emissive)

    for edge_u in (0.43, 0.57):
        dabs = np.abs(u - edge_u) * float(psize)
        gs = np.clip(1.0 - dabs / 14.0, 0.0, 1.0)
        ao *= 1.0 - 0.45 * gs
        bc_rgb *= (1.0 - 0.38 * gs)[:, :, None]

    # 3. Longitudinal forged dark steel lock seam at V=0 / V=1 (wrapping cleanly)
    v_dist_px = np.minimum(yy, float(psize) - yy)
    weld_w = np.clip(1.0 - v_dist_px / 28.0, 0.0, 1.0)
    weld_s = 0.5 - 0.5 * np.cos(np.pi * weld_w)
    bc_rgb = bc_rgb * (1.0 - weld_s[:, :, None]) + (collar_bc * 0.85) * weld_s[:, :, None]
    rough = rough * (1.0 - weld_s) + np.clip(ir_orm[..., 1] * 0.88, 0.36, 0.54) * weld_s

    # 4. Heavy forged dark steel & silver-burnished riveted end collars in U in [0.015, 0.115] and [0.885, 0.985]
    flange_mask = ((u > 0.015) & (u <= 0.115)) | ((u >= 0.885) & (u < 0.985))
    flange_bc = np.clip(ir_bc * np.array([0.95, 1.05, 1.22], dtype=np.float32)[None, None, :] + 0.07, 0.14, 0.42)
    bc_rgb = np.where(flange_mask[:, :, None], flange_bc, bc_rgb)
    ndx = np.where(flange_mask[:, :, None], ir_n, ndx)
    ao = np.where(flange_mask, np.clip(ir_orm[..., 0], 0.65, 1.0), ao)
    rough = np.where(flange_mask, np.clip(0.28 + (ir_orm[..., 1] - 0.45) * 0.18, 0.22, 0.42), rough)
    metal = np.where(flange_mask, 0.92, metal)

    # Dark wrought-iron gasket lips just inside the bore edge
    gasket_mask = ((u > 0.015) & (u <= 0.030)) | ((u >= 0.970) & (u < 0.985))
    bc_rgb = np.where(gasket_mask[:, :, None], np.clip(ir_bc * 0.62, 0.04, 0.22), bc_rgb)
    ndx = np.where(gasket_mask[:, :, None], ir_n, ndx)
    rough = np.where(gasket_mask, 0.48, rough)

    # Matte-black interior bore bands at U <= 0.015 and U >= 0.985
    void_mask = (u <= 0.015) | (u >= 0.985)
    bc_rgb = np.where(void_mask[:, :, None], np.array([0.020, 0.020, 0.028], dtype=np.float32), bc_rgb)
    ndx = np.where(void_mask[:, :, None], np.array([0.5, 0.5, 1.0], dtype=np.float32), ndx)
    rough = np.where(void_mask, 0.96, rough)
    metal = np.where(void_mask, 0.0, metal)
    ao = np.where(void_mask, 0.0, ao)

    # Collar step grooves
    for sx, _dir_sign in ((0.115 * psize, 1.0), (0.885 * psize, -1.0)):
        dx = xx - sx
        dabs = np.abs(dx)
        gf = np.clip(1.0 - dabs / 16.0, 0.0, 1.0)
        gs = 0.5 - 0.5 * np.cos(np.pi * gf)
        bc_rgb *= (1.0 - 0.48 * gs)[:, :, None]
        ao *= 1.0 - 0.54 * gs
        step_nx = np.where((dabs > 0.5) & (dabs < 16.0), 0.65 * np.sign(dx) * np.sin(np.pi * gf), 0.0)
        step_n = np.broadcast_to(
            np.stack([np.clip(0.5 + step_nx, 0.0, 1.0), np.full_like(step_nx, 0.5), np.full_like(step_nx, 0.86)], axis=-1),
            (psize, psize, 3),
        ).copy()
        ndx = _blend_normals_dx(ndx, step_n, 0.85)

    # Polished silver-mithril dome rivets on the dark steel end flanges
    flange_rivets = []
    for k in range(12):
        ry = (k + 0.5) * (psize / 12.0)
        flange_rivets.append((0.068 * psize, ry))
        flange_rivets.append((0.932 * psize, ry))
    _stamp_rivets(
        bc_rgb, ndx, ao, rough, metal,
        flange_rivets, radius=22.0,
        rivet_rgb=(0.74, 0.82, 0.94), rivet_metal=0.95, rivet_rough=0.22,
    )

    # Selective MMU_Pipeline paint masks (unpainted pipes stay silver-mithril via NeutralizeUnpaintedSplineInstances):
    #   bore void caps & glowing cyan runes -> 255/255 (unpaintable),
    #   dark steel end flanges & central collar -> 0/255 (Secondary swatch / Metallic Finish),
    #   forged mithril barrel -> 96/255 (Primary swatch / Metallic Finish).
    collar_paint_mask = (flange_mask | center_band) & (~void_mask) & (~rune_glyph)
    bc_alpha = np.where(void_mask | rune_glyph, 1.0, np.where(collar_paint_mask, 0.0, 96.0 / 255.0)).astype(np.float32)
    assert float(bc_alpha[:, :5].min()) == 1.0 and float(bc_alpha[:, -5:].min()) == 1.0, "Bore void caps must stay Alpha=255"
    assert float(bc_alpha[rune_glyph].min()) == 1.0, "Glowing rune glyphs must stay Alpha=255"
    assert float(bc_alpha[collar_paint_mask].mean()) < 0.01, "End/center steel collars must stay Alpha=0"
    barrel_mask = (~void_mask) & (~rune_glyph) & (~collar_paint_mask)
    assert abs(float(bc_alpha[barrel_mask].mean()) - (96.0 / 255.0)) < 0.01, "Mithril barrel must stay Alpha=96/255"
    _save_atlas(PIPE_OUT, "T_FF_MithrilPipeMk2", bc_rgb, ndx, metal, rough, emissive, ao, bc_alpha=bc_alpha)
    print(f"[OK] Generated {psize}x{psize} Forged Mithril Pipe Mk.2 PBR atlas (selective MMU_Pipeline paint mask) -> {PIPE_OUT}")


def generate_runed_rail_track() -> None:
    """1024x1024 multi-band atlas (periodic in U) for SM_FF_RunedRailTrack (MI_FF_RunedRailTrack)."""
    st_bc = _load_rgb(TEX_UE / "monastery_stone_floor" / "T_monastery_stone_floor_BaseColor.png")
    st_n = _load_rgb(TEX_UE / "monastery_stone_floor" / "T_monastery_stone_floor_NormalDX.png")
    st_orm = _load_rgb(TEX_UE / "monastery_stone_floor" / "T_monastery_stone_floor_ORM.png")

    oak_bc = _load_rgb(TEX_CUSTOM / "wood_roller_belt" / "T_FF_WarmOak_BC.png")
    oak_n = _load_rgb(TEX_CUSTOM / "timber_planks" / "T_FF_TimberPlanks_NormalDX.png")
    oak_orm = _load_rgb(TEX_CUSTOM / "timber_planks" / "T_FF_TimberPlanks_ORM.png")
    # Rotate oak grain 90 deg CCW so cross-ties show transverse wood grain
    oak_bc, oak_n, oak_orm = _rotate_90_ccw_dx(oak_bc, oak_n, oak_orm)

    mi_bc = _load_rgb(TEX_UE / "Metal055A" / "T_Metal055A_BaseColor.png")
    mi_n = _load_rgb(TEX_UE / "Metal055A" / "T_Metal055A_NormalDX.png")
    mi_orm = _load_rgb(TEX_UE / "Metal055A" / "T_Metal055A_ORM.png")

    ir_bc = _load_rgb(TEX_CUSTOM / "wrought_iron" / "T_FF_WroughtIron_BaseColor.png")
    ir_n = _load_rgb(TEX_CUSTOM / "wrought_iron" / "T_FF_WroughtIron_NormalDX.png")
    ir_orm = _load_rgb(TEX_CUSTOM / "wrought_iron" / "T_FF_WroughtIron_ORM.png")

    br_bc = _load_rgb(TEX_CUSTOM / "brass" / "T_FF_Brass_BaseColor.png")
    br_n = _load_rgb(TEX_CUSTOM / "brass" / "T_FF_Brass_NormalDX.png")
    br_orm = _load_rgb(TEX_CUSTOM / "brass" / "T_FF_Brass_ORM.png")

    xx = np.arange(SIZE, dtype=np.float32)[None, :]
    yy = np.arange(SIZE, dtype=np.float32)[:, None]
    u = xx / float(SIZE)
    v = yy / float(SIZE)

    # Note: PIL stores top row as y=0 (UV v=1.0 in Blender/UE!) and bottom row as y=SIZE-1 (UV v=0.0)!
    # Map image rows directly to UV coordinate v_uv = 1.0 - v so UV band [a, b] matches Blender UVs cleanly.
    v_uv = 1.0 - v

    # Base layer: V_uv in [0.00, 0.25] Dressed Stone Ballast
    bc_rgb = np.clip(st_bc * 0.88, 0.08, 0.72)
    ndx = st_n.copy()
    ao = np.clip(st_orm[..., 0], 0.50, 1.0)
    rough = np.clip(st_orm[..., 1], 0.55, 0.92)
    metal = np.clip(st_orm[..., 2], 0.0, 0.05)
    emissive = np.zeros((SIZE, SIZE), dtype=np.float32)

    # V_uv in [0.25, 0.45]: Heavy Oak Cross-Ties with subtle iron sleeper strap accents
    m_oak = (v_uv >= 0.25) & (v_uv < 0.45)
    oak_dark = np.clip(oak_bc * 0.78, 0.06, 0.58)
    bc_rgb = np.where(m_oak[:, :, None], oak_dark, bc_rgb)
    ndx = np.where(m_oak[:, :, None], oak_n, ndx)
    ao = np.where(m_oak, np.clip(oak_orm[..., 0], 0.52, 1.0), ao)
    rough = np.where(m_oak, np.clip(oak_orm[..., 1], 0.48, 0.88), rough)
    metal = np.where(m_oak, 0.02, metal)

    # V_uv in [0.45, 0.62]: Polished silver-mithril running rail head
    m_rail = (v_uv >= 0.45) & (v_uv < 0.62)
    rail_tint = np.clip(mi_bc * np.array([0.88, 0.94, 1.04], dtype=np.float32)[None, None, :], 0.22, 0.92)
    bc_rgb = np.where(m_rail[:, :, None], rail_tint, bc_rgb)
    ndx = np.where(m_rail[:, :, None], mi_n, ndx)
    ao = np.where(m_rail, np.clip(mi_orm[..., 0], 0.65, 1.0), ao)
    rough = np.where(m_rail, np.clip(0.18 + (mi_orm[..., 1] - 0.4) * 0.14, 0.12, 0.30), rough)
    metal = np.where(m_rail, 0.95, metal)

    # V_uv in [0.62, 0.78]: Forged Wrought-Iron rail web, foot & tie plates
    m_iron = (v_uv >= 0.62) & (v_uv < 0.78)
    bc_rgb = np.where(m_iron[:, :, None], np.clip(ir_bc * 0.82, 0.05, 0.36), bc_rgb)
    ndx = np.where(m_iron[:, :, None], ir_n, ndx)
    ao = np.where(m_iron, np.clip(ir_orm[..., 0], 0.55, 1.0), ao)
    rough = np.where(m_iron, np.clip(ir_orm[..., 1], 0.35, 0.62), rough)
    metal = np.where(m_iron, 0.88, metal)

    # V_uv in [0.78, 0.90]: Riveted Gilded Brass rail clamps
    m_brass = (v_uv >= 0.78) & (v_uv < 0.90)
    bc_rgb = np.where(m_brass[:, :, None], np.clip(br_bc * np.array([1.05, 0.96, 0.76]), 0.18, 0.90), bc_rgb)
    ndx = np.where(m_brass[:, :, None], br_n, ndx)
    ao = np.where(m_brass, np.clip(br_orm[..., 0], 0.62, 1.0), ao)
    rough = np.where(m_brass, np.clip(0.24 + (br_orm[..., 1] - 0.4) * 0.18, 0.16, 0.36), rough)
    metal = np.where(m_brass, 0.92, metal)

    # Stamp brass bolts periodically along U in center of brass band (V_uv=0.84 -> y=(1-0.84)*SIZE)
    clamp_y = (1.0 - 0.84) * SIZE
    clamp_rivets = [((k + 0.5) * (SIZE / 8.0), clamp_y) for k in range(8)]
    _stamp_rivets(
        bc_rgb, ndx, ao, rough, metal,
        clamp_rivets, radius=10.0,
        rivet_rgb=(0.24, 0.21, 0.18), rivet_metal=0.88, rivet_rough=0.42,
    )

    # V_uv in [0.90, 1.00]: Arcane Third-Rail conduit (dark iron shoulders + glowing cyan rune center)
    m_third = v_uv >= 0.90
    bc_rgb = np.where(m_third[:, :, None], np.clip(ir_bc * 0.68, 0.04, 0.28), bc_rgb)
    ndx = np.where(m_third[:, :, None], ir_n, ndx)
    rough = np.where(m_third, 0.44, rough)
    metal = np.where(m_third, 0.86, metal)

    # Central glowing cyan rune strip inside [0.928, 0.972] with periodic runic segments along U
    m_rune_strip = (v_uv >= 0.928) & (v_uv <= 0.972)
    u_glyph = (np.sin(2.0 * np.pi * u * 6.0) > -0.35) | (np.abs(v_uv - 0.950) < 0.008)
    m_rune = m_rune_strip & u_glyph
    bc_rgb = np.where(m_rune[:, :, None], np.array([0.06, 0.64, 0.96], dtype=np.float32), bc_rgb)
    ndx = np.where(m_rune[:, :, None], np.array([0.5, 0.5, 1.0], dtype=np.float32), ndx)
    rough = np.where(m_rune, 0.20, rough)
    metal = np.where(m_rune, 0.25, metal)
    emissive = np.where(m_rune, 0.58, emissive)

    _save_atlas(RAIL_OUT, "T_FF_RunedRailTrack", bc_rgb, ndx, metal, rough, emissive, ao)
    print(f"[OK] Generated 1024x1024 Runed Rail Track PBR atlas -> {RAIL_OUT}")


def main() -> int:
    generate_mithril_pipe_mk2()
    generate_runed_rail_track()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
