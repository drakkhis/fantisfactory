#!/usr/bin/env python3
"""
Generate 32 spline-safe 1024x1024 flanged pipe PBR atlases (BC, DirectX Normal, MREO)
for FantisFactory Customizer Finishes & Glamours on Mk.1 Copper & Mk.2 Mithril Pipes,
plus assets/packs/manifests/ue_import_manifest_pipe_finishes.json and a QA contact sheet.

CRITICAL INVARIANTS:
  - Matches both SM_FF_CopperPipe_Mk1 and SM_FF_MithrilPipe_Mk2 UV0 layout:
      * U <= 0.015 & U >= 0.985 : matte-black recessed bore void (Alpha = 255 unpaintable)
      * U in (0.015, 0.028] & [0.972, 0.985) : dark gasket lip (Alpha = 0 Secondary)
      * U in (0.028, 0.120] & [0.880, 0.972) : beveled riveted end flange collars (Alpha = 0 Secondary)
      * U in (0.120, 0.880)                  : tiled finish barrel (1x U, 3x V; Alpha = 96/255 Primary)
  - MREO channel packing (MMU_Pipeline 'Roghness' sampler — NOT ORM!):
      * R = Metallic, G = Roughness, B = EmissiveMask (0), A = AO
  - DirectX Normal (+Y down).
  - 0 new shaders (runtime UMaterialInstanceDynamic parented to MI_FF_CopperPipe_Mk1 / MI_FF_MithrilPipe_Mk2).

Run:
  .venv/bin/python tools/generate_pipe_finish_textures.py
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT = REPO_ROOT / "assets" / "textures" / "pipe_finishes"
MANIFEST_OUT = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest_pipe_finishes.json"
QA_OUT = Path("/tmp/QA_PipeFinishes_Sample.png")
IRON_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron"

SIZE = 1024


@dataclass(frozen=True)
class PipeFinishSpec:
    slug: str
    family: str  # "wood", "stone", "metal"
    bc_rel: str
    n_rel: str
    orm_rel: str
    rough_min: float
    rough_max: float


def _cust(slug: str, family: str, rmin: float, rmax: float) -> PipeFinishSpec:
    base = f"assets/textures/customizer_finishes/{slug}/T_FF_Cust_{slug}"
    return PipeFinishSpec(
        slug=slug,
        family=family,
        bc_rel=f"{base}_BaseColor.png",
        n_rel=f"{base}_NormalDX.png",
        orm_rel=f"{base}_ORM.png",
        rough_min=rmin,
        rough_max=rmax,
    )


FINISH_SPECS: list[PipeFinishSpec] = [
    # --- WOODS (9) ---
    PipeFinishSpec(
        "Wood_WarmOak", "wood",
        "assets/textures/custom/wood_roller_belt/T_FF_WarmOak_BC.png",
        "assets/textures/custom/timber_planks/T_FF_TimberPlanks_NormalDX.png",
        "assets/textures/custom/timber_planks/T_FF_TimberPlanks_ORM.png",
        0.50, 0.86,
    ),
    PipeFinishSpec(
        "Wood_TimberPlanks", "wood",
        "assets/textures/custom/timber_planks/T_FF_TimberPlanks_BaseColor.png",
        "assets/textures/custom/timber_planks/T_FF_TimberPlanks_NormalDX.png",
        "assets/textures/custom/timber_planks/T_FF_TimberPlanks_ORM.png",
        0.52, 0.88,
    ),
    PipeFinishSpec(
        "Wood_Mahogany", "wood",
        "assets/textures/custom/mahogany/T_FF_Mahogany_BaseColor.png",
        "assets/textures/custom/mahogany/T_FF_Mahogany_NormalDX.png",
        "assets/textures/custom/mahogany/T_FF_Mahogany_ORM.png",
        0.46, 0.82,
    ),
    _cust("Wood_GoldenPine", "wood", 0.50, 0.84),
    _cust("Wood_SilverMaple", "wood", 0.48, 0.80),
    _cust("Wood_Redwood", "wood", 0.50, 0.84),
    _cust("Wood_PaleBirch", "wood", 0.48, 0.80),
    _cust("Wood_SmokedEbony", "wood", 0.52, 0.86),
    _cust("Wood_Driftwood", "wood", 0.62, 0.92),

    # --- STONES (12) ---
    PipeFinishSpec(
        "Stone_DressedLimestone", "stone",
        "assets/textures/ue_ready/monastery_stone_floor/T_monastery_stone_floor_BaseColor.png",
        "assets/textures/ue_ready/monastery_stone_floor/T_monastery_stone_floor_NormalDX.png",
        "assets/textures/ue_ready/monastery_stone_floor/T_monastery_stone_floor_ORM.png",
        0.64, 0.94,
    ),
    PipeFinishSpec(
        "Stone_DarkBasalt", "stone",
        "assets/textures/custom/dark_basalt/T_FF_DarkBasalt_BaseColor.png",
        "assets/textures/custom/dark_basalt/T_FF_DarkBasalt_NormalDX.png",
        "assets/textures/custom/dark_basalt/T_FF_DarkBasalt_ORM.png",
        0.62, 0.92,
    ),
    PipeFinishSpec(
        "Stone_RoughFieldstone", "stone",
        "assets/textures/ue_ready/old_stone_wall/T_old_stone_wall_BaseColor.png",
        "assets/textures/ue_ready/old_stone_wall/T_old_stone_wall_NormalDX.png",
        "assets/textures/ue_ready/old_stone_wall/T_old_stone_wall_ORM.png",
        0.68, 0.95,
    ),
    PipeFinishSpec(
        "Stone_CastleBrick", "stone",
        "assets/textures/ue_ready/castle_brick_01/T_castle_brick_01_BaseColor.png",
        "assets/textures/ue_ready/castle_brick_01/T_castle_brick_01_NormalDX.png",
        "assets/textures/ue_ready/castle_brick_01/T_castle_brick_01_ORM.png",
        0.66, 0.94,
    ),
    PipeFinishSpec(
        "Stone_Cobblestone", "stone",
        "assets/textures/ue_ready/cobblestone_01/T_cobblestone_01_BaseColor.png",
        "assets/textures/ue_ready/cobblestone_01/T_cobblestone_01_NormalDX.png",
        "assets/textures/ue_ready/cobblestone_01/T_cobblestone_01_ORM.png",
        0.64, 0.94,
    ),
    PipeFinishSpec(
        "Stone_SlateShingles", "stone",
        "assets/textures/custom/hub_arch/T_FF_SlateShingles_BaseColor.png",
        "assets/textures/custom/hub_arch/T_FF_SlateShingles_NormalDX.png",
        "assets/textures/custom/hub_arch/T_FF_SlateShingles_ORM.png",
        0.58, 0.90,
    ),
    PipeFinishSpec(
        "Stone_BurnishedMarble", "stone",
        "assets/textures/custom/polished_marble/T_FF_PolishedMarble_BaseColor.png",
        "assets/textures/custom/polished_marble/T_FF_PolishedMarble_NormalDX.png",
        "assets/textures/custom/polished_marble/T_FF_PolishedMarble_ORM.png",
        0.30, 0.62,
    ),
    _cust("Stone_Sandstone", "stone", 0.66, 0.94),
    _cust("Stone_RedGranite", "stone", 0.60, 0.90),
    _cust("Stone_BlueSlate", "stone", 0.56, 0.88),
    _cust("Stone_MossyStone", "stone", 0.66, 0.95),
    _cust("Stone_ObsidianAshlar", "stone", 0.36, 0.68),

    # --- METALS (11) ---
    PipeFinishSpec(
        "Metal_WroughtIron", "metal",
        "assets/textures/custom/wrought_iron/T_FF_WroughtIron_BaseColor.png",
        "assets/textures/custom/wrought_iron/T_FF_WroughtIron_NormalDX.png",
        "assets/textures/custom/wrought_iron/T_FF_WroughtIron_ORM.png",
        0.34, 0.66,
    ),
    PipeFinishSpec(
        "Metal_AntiqueBrass", "metal",
        "assets/textures/custom/brass/T_FF_Brass_BaseColor.png",
        "assets/textures/custom/brass/T_FF_Brass_NormalDX.png",
        "assets/textures/custom/brass/T_FF_Brass_ORM.png",
        0.24, 0.54,
    ),
    PipeFinishSpec(
        "Metal_HammeredCopper", "metal",
        "assets/textures/ue_ready/Metal047B/T_Metal047B_BaseColor.png",
        "assets/textures/ue_ready/Metal047B/T_Metal047B_NormalDX.png",
        "assets/textures/ue_ready/Metal047B/T_Metal047B_ORM.png",
        0.24, 0.54,
    ),
    PipeFinishSpec(
        "Metal_VerdigrisPatina", "metal",
        "assets/textures/custom/patina_copper/T_FF_PatinaCopper_BaseColor.png",
        "assets/textures/custom/patina_copper/T_FF_PatinaCopper_NormalDX.png",
        "assets/textures/custom/patina_copper/T_FF_PatinaCopper_ORM.png",
        0.34, 0.84,
    ),
    PipeFinishSpec(
        "Metal_MithrilSteel", "metal",
        "assets/textures/ue_ready/Metal055A/T_Metal055A_BaseColor.png",
        "assets/textures/ue_ready/Metal055A/T_Metal055A_NormalDX.png",
        "assets/textures/ue_ready/Metal055A/T_Metal055A_ORM.png",
        0.20, 0.44,
    ),
    PipeFinishSpec(
        "Metal_SunGold", "metal",
        "assets/textures/custom/sungold/T_FF_SunGold_BaseColor.png",
        "assets/textures/custom/sungold/T_FF_SunGold_NormalDX.png",
        "assets/textures/custom/sungold/T_FF_SunGold_ORM.png",
        0.18, 0.42,
    ),
    _cust("Metal_ForgedBronze", "metal", 0.28, 0.56),
    _cust("Metal_AgedPewter", "metal", 0.34, 0.62),
    _cust("Metal_BluedSteel", "metal", 0.24, 0.50),
    _cust("Metal_Damascus", "metal", 0.22, 0.48),
    _cust("Metal_Orichalcum", "metal", 0.20, 0.44),
]


def _load_tiled_rgb(path: Path, size: int = SIZE, v_repeats: int = 3) -> np.ndarray:
    """Load RGB texture tiled 1x along U (width) and v_repeats along V (height) seamlessly."""
    if not path.is_file():
        raise FileNotFoundError(f"Missing source texture: {path}")
    tile_h = max(1, round(size / float(v_repeats)))
    with Image.open(path) as im:
        rs = im.convert("RGB").resize((size, tile_h), Image.Resampling.BICUBIC)
        arr = np.asarray(rs, dtype=np.float32) / 255.0
    yy = np.arange(size, dtype=np.int32)
    # Exact periodic mapping over [0, size) -> [0, tile_h) repeating v_repeats times
    src_y = np.floor((yy.astype(np.float64) * v_repeats / float(size)) % 1.0 * tile_h).astype(np.int32)
    src_y = np.clip(src_y, 0, tile_h - 1)
    return arr[src_y, :, :].copy()


def _load_rgb(path: Path, size: int = SIZE) -> np.ndarray:
    if not path.is_file():
        raise FileNotFoundError(f"Missing source texture: {path}")
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB").resize((size, size), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0


def _blend_normals_dx(base_n: np.ndarray, detail_n: np.ndarray, weight: float = 0.75) -> np.ndarray:
    b = base_n * 2.0 - 1.0
    d = detail_n * 2.0 - 1.0
    nx = b[..., 0] + d[..., 0] * weight
    ny = b[..., 1] + d[..., 1] * weight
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
            shade = 1.14 - 0.34 * r2[rmask]
            bc[rmask] = np.clip(np.array(rivet_rgb, dtype=np.float32)[None, :] * shade[:, None], 0.02, 0.96)
            rough[rmask] = np.clip(rivet_rough + 0.10 * r2[rmask], 0.18, 0.65)
            metal[rmask] = rivet_metal
        ring = (r2 >= 0.94) & (r2 < 1.56)
        if np.any(ring):
            rf = np.clip(1.0 - (np.sqrt(r2[ring]) - 0.97) / 0.28, 0.0, 1.0)
            ao[ring] *= 1.0 - 0.46 * rf
            bc[ring] *= (1.0 - 0.36 * rf)[:, None]


def _generate_one(
    spec: PipeFinishSpec,
    iron_bc: np.ndarray,
    iron_n: np.ndarray,
    iron_orm: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    src_bc = _load_tiled_rgb(REPO_ROOT / spec.bc_rel, SIZE, v_repeats=3)
    src_n = _load_tiled_rgb(REPO_ROOT / spec.n_rel, SIZE, v_repeats=3)
    src_orm = _load_tiled_rgb(REPO_ROOT / spec.orm_rel, SIZE, v_repeats=3)

    xx = np.arange(SIZE, dtype=np.float32)[None, :]
    yy = np.arange(SIZE, dtype=np.float32)[:, None]
    u = xx / float(SIZE)

    bc_rgb = src_bc.copy()
    ndx = src_n.copy()
    ao = np.clip(src_orm[..., 0], 0.45, 1.0)
    rough = np.clip(spec.rough_min + src_orm[..., 1] * (spec.rough_max - spec.rough_min), spec.rough_min, spec.rough_max)

    if spec.family in ("wood", "stone"):
        metal = np.clip(src_orm[..., 2], 0.0, 0.04)
    elif spec.slug == "Metal_VerdigrisPatina":
        metal = np.clip(src_orm[..., 2], 0.25, 0.88)
    else:
        metal = np.clip(np.maximum(src_orm[..., 2], 0.82), 0.82, 0.96)

    # 1. Subtle longitudinal bottom join seam near V=0 / V=1
    v_dist_px = np.minimum(yy, float(SIZE) - yy)
    seam_w = np.clip(1.0 - v_dist_px / 14.0, 0.0, 1.0)
    seam_s = 0.5 - 0.5 * np.cos(np.pi * seam_w)
    bc_rgb = bc_rgb * (1.0 - 0.30 * seam_s[:, :, None])
    ao *= 1.0 - 0.32 * seam_s
    y_signed = np.where(yy < SIZE * 0.5, yy, yy - float(SIZE))
    seam_ny = np.where((v_dist_px > 1.0) & (v_dist_px < 14.0), -0.35 * np.sign(y_signed) * seam_s, 0.0)
    seam_n = np.broadcast_to(
        np.stack([np.full_like(seam_ny, 0.5), np.clip(0.5 + seam_ny, 0.0, 1.0), np.full_like(seam_ny, 0.94)], axis=-1),
        (SIZE, SIZE, 3),
    ).copy()
    ndx = _blend_normals_dx(ndx, seam_n, 0.55)

    # 2. Raised end flange collars: U in (0.028, 0.120] and [0.880, 0.972)
    flange_mask = ((u > 0.028) & (u <= 0.120)) | ((u >= 0.880) & (u < 0.972))
    if spec.family == "metal":
        flange_bc = np.clip(src_bc * 0.84, 0.03, 0.92)
        flange_n = src_n
        flange_rough = np.clip(rough * 0.90, 0.18, 0.60)
        flange_metal = np.clip(metal + 0.04, 0.35, 0.96)
        flange_ao = np.clip(ao, 0.60, 1.0)
        # Contrast rivets slightly against collar luminance
        avg_luma = float(flange_bc.mean())
        rivet_rgb = (0.20, 0.18, 0.17) if avg_luma > 0.32 else (0.62, 0.60, 0.56)
        rivet_metal, rivet_rough = 0.90, 0.36
    else:
        # Banded stave/masonry hoop collars: riveted dark wrought-iron blended subtly with finish tone
        flange_bc = np.clip(iron_bc * 0.72 + src_bc * 0.22, 0.04, 0.42)
        flange_n = _blend_normals_dx(iron_n, src_n, 0.25)
        flange_rough = np.clip(0.36 + (iron_orm[..., 1] - 0.45) * 0.20, 0.30, 0.56)
        flange_metal = np.full((SIZE, SIZE), 0.86, dtype=np.float32)
        flange_ao = np.clip(iron_orm[..., 0], 0.58, 1.0)
        rivet_rgb = (0.46, 0.40, 0.32)
        rivet_metal, rivet_rough = 0.88, 0.40

    bc_rgb = np.where(flange_mask[:, :, None], flange_bc, bc_rgb)
    ndx = np.where(flange_mask[:, :, None], flange_n, ndx)
    rough = np.where(flange_mask, flange_rough, rough)
    metal = np.where(flange_mask, flange_metal, metal)
    ao = np.where(flange_mask, flange_ao, ao)

    # 3. Dark wrought-iron gasket lips: U in (0.015, 0.028] and [0.972, 0.985)
    gasket_mask = ((u > 0.015) & (u <= 0.028)) | ((u >= 0.972) & (u < 0.985))
    bc_rgb = np.where(gasket_mask[:, :, None], np.clip(iron_bc * 0.50, 0.02, 0.24), bc_rgb)
    ndx = np.where(gasket_mask[:, :, None], iron_n, ndx)
    rough = np.where(gasket_mask, 0.50, rough)
    metal = np.where(gasket_mask, 0.84, metal)
    ao = np.where(gasket_mask, ao * 0.72, ao)

    # 4. Crisp beveled step grooves at U = 0.120 & U = 0.880 + collar AO bleed on barrel
    for sx, dir_sign in ((0.120 * SIZE, 1.0), (0.880 * SIZE, -1.0)):
        dx = xx - sx
        dabs = np.abs(dx)
        gf = np.clip(1.0 - dabs / 7.0, 0.0, 1.0)
        gs = 0.5 - 0.5 * np.cos(np.pi * gf)
        bc_rgb *= (1.0 - 0.45 * gs)[:, :, None]
        ao *= 1.0 - 0.52 * gs
        step_nx = np.where((dabs > 0.5) & (dabs < 7.0), 0.65 * np.sign(dx) * np.sin(np.pi * gf), 0.0)
        step_n = np.broadcast_to(
            np.stack([np.clip(0.5 + step_nx, 0.0, 1.0), np.full_like(step_nx, 0.5), np.full_like(step_nx, 0.88)], axis=-1),
            (SIZE, SIZE, 3),
        ).copy()
        ndx = _blend_normals_dx(ndx, step_n, 0.85)
        barrel_shadow = np.clip(1.0 - (dx * dir_sign) / 24.0, 0.0, 1.0) * ((dx * dir_sign) > 0.0)
        bc_rgb *= (1.0 - 0.34 * (barrel_shadow ** 1.6))[:, :, None]
        ao *= 1.0 - 0.38 * (barrel_shadow ** 1.6)

    # 5. Stamp 12 dome rivets around both end flanges
    flange_rivets: list[tuple[float, float]] = []
    for k in range(12):
        ry = (k + 0.5) * (SIZE / 12.0)
        flange_rivets.append((0.072 * SIZE, ry))
        flange_rivets.append((0.928 * SIZE, ry))
    _stamp_rivets(
        bc_rgb, ndx, ao, rough, metal,
        flange_rivets,
        radius=10.5,
        rivet_rgb=rivet_rgb,
        rivet_metal=rivet_metal,
        rivet_rough=rivet_rough,
    )

    # 6. Matte-black recessed interior bore void: U <= 0.015 and U >= 0.985
    void_mask = (u <= 0.015) | (u >= 0.985)
    bc_rgb = np.where(void_mask[:, :, None], np.array([0.004, 0.004, 0.004], dtype=np.float32), bc_rgb)
    ndx = np.where(void_mask[:, :, None], np.array([0.5, 0.5, 1.0], dtype=np.float32), ndx)
    rough = np.where(void_mask, 0.98, rough)
    metal = np.where(void_mask, 0.0, metal)
    ao = np.where(void_mask, 0.0, ao)

    # 7. Selective MMU_Pipeline Alpha paint mask:
    #    bore void -> 255 (unpaintable), flanges/gasket -> 0 (Secondary), barrel -> 96/255 (Primary)
    collar_or_gasket = flange_mask | gasket_mask
    bc_rgba = np.ones((SIZE, SIZE, 4), dtype=np.float32)
    bc_rgba[..., :3] = np.clip(bc_rgb, 0.0, 1.0)
    bc_rgba[..., 3] = np.where(void_mask, 1.0, np.where(collar_or_gasket, 0.0, 96.0 / 255.0))
    bc_u8 = (bc_rgba * 255.0).round().astype(np.uint8)

    # Sanity assertions
    assert int(bc_u8[:, :5, 3].min()) == 255 and int(bc_u8[:, -5:, 3].min()) == 255
    assert int(bc_u8[:, SIZE // 2, 3].mean()) == 96
    assert int(bc_u8[:, int(0.072 * SIZE), 3].mean()) == 0

    n_u8 = (np.clip(ndx, 0.0, 1.0) * 255.0).round().astype(np.uint8)

    # MREO packing: R=Metallic, G=Roughness, B=Emissive(0), A=AO
    mreo = np.zeros((SIZE, SIZE, 4), dtype=np.float32)
    mreo[..., 0] = np.clip(metal, 0.0, 1.0)
    mreo[..., 1] = np.clip(rough, 0.0, 1.0)
    mreo[..., 2] = 0.0
    mreo[..., 3] = np.clip(ao, 0.0, 1.0)
    mreo_u8 = (mreo * 255.0).round().astype(np.uint8)
    assert int(mreo_u8[..., 2].max()) == 0, "Pipe finish emissive mask (MREO.B) must be 0"

    out_dir = OUT_ROOT / spec.slug
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"T_FF_PipeFin_{spec.slug}"
    Image.fromarray(bc_u8, "RGBA").save(out_dir / f"{stem}_BC.png", optimize=True)
    Image.fromarray(n_u8, "RGB").save(out_dir / f"{stem}_N.png", optimize=True)
    Image.fromarray(mreo_u8, "RGBA").save(out_dir / f"{stem}_MREO.png", optimize=True)
    return bc_u8, n_u8, mreo_u8


def _write_manifest() -> None:
    textures_entries: list[dict[str, str]] = []
    for spec in FINISH_SPECS:
        dest_folder = f"/FantisFactoryIcons/Materials/PipeFinishes/{spec.slug}"
        stem = f"T_FF_PipeFin_{spec.slug}"
        rel_dir = f"assets/textures/pipe_finishes/{spec.slug}"
        textures_entries.append({
            "name": f"{stem}_BC",
            "dest_folder": dest_folder,
            "file": f"{rel_dir}/{stem}_BC.png",
            "kind": "srgb",
        })
        textures_entries.append({
            "name": f"{stem}_N",
            "dest_folder": dest_folder,
            "file": f"{rel_dir}/{stem}_N.png",
            "kind": "normal",
        })
        textures_entries.append({
            "name": f"{stem}_MREO",
            "dest_folder": dest_folder,
            "file": f"{rel_dir}/{stem}_MREO.png",
            "kind": "orm",
        })

    manifest = {
        "save_dirs": [
            "/FantisFactory/Tier06/Materials",
            "/FantisFactoryIcons/Materials/PipeFinishes",
        ],
        "material_instances": [
            {
                "name": "MI_FF_MithrilPipe_Mk2",
                "dest_folder": "/FantisFactory/Tier06/Materials",
                "texture_folder": "/FantisFactory/Tier06/Materials/Textures",
                "parent": "/Game/FactoryGame/Buildable/Factory/Pipeline/Material/MI_PipelineBase",
                "textures": {
                    "Albedo": {
                        "file": "assets/textures/custom/mithril_pipe_mk2/T_FF_MithrilPipeMk2_BC.png",
                        "kind": "srgb",
                    },
                    "Normal": {
                        "file": "assets/textures/custom/mithril_pipe_mk2/T_FF_MithrilPipeMk2_N.png",
                        "kind": "normal",
                    },
                    "Roghness": {
                        "file": "assets/textures/custom/mithril_pipe_mk2/T_FF_MithrilPipeMk2_MREO.png",
                        "kind": "orm",
                    },
                },
                "scalars": {
                    "MeshLength": 10000.0,
                    "TextureTiling": 10000.0,
                    "MaskOffset": 0.0,
                },
            }
        ],
        "textures": textures_entries,
    }
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Wrote UE import manifest ({len(textures_entries)} textures + 1 MI) -> {MANIFEST_OUT}")


def _write_qa_sheet(samples: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]) -> None:
    order = [
        "Wood_Redwood",
        "Wood_WarmOak",
        "Stone_BurnishedMarble",
        "Stone_ObsidianAshlar",
        "Metal_Damascus",
        "Metal_SunGold",
    ]
    tile = 256
    pad = 8
    header = 26
    cols = 4  # BC, Normal, MREO (RGB), Alpha Mask
    rows = len(order)
    w = pad + cols * (tile + pad)
    h = pad + header + rows * (tile + header + pad)
    canvas = Image.new("RGB", (w, h), (34, 37, 42))
    draw = ImageDraw.Draw(canvas)
    col_labels = ["BaseColor (RGB)", "Normal (DX)", "MREO (R=Met G=Rgh B=Emis)", "BC Alpha (Paint Mask)"]
    for ci, lbl in enumerate(col_labels):
        draw.text((pad + ci * (tile + pad) + 4, pad + 4), lbl, fill=(230, 230, 230))

    for ri, slug in enumerate(order):
        bc_u8, n_u8, mreo_u8 = samples[slug]
        y0 = pad + header + ri * (tile + header + pad)
        draw.text((pad + 4, y0 + 4), f"{slug}  (barrel Met={mreo_u8[:, SIZE//2, 0].mean()/255:.2f} Rgh={mreo_u8[:, SIZE//2, 1].mean()/255:.2f})", fill=(245, 220, 160))
        y_img = y0 + header
        imgs = [
            Image.fromarray(bc_u8[..., :3], "RGB"),
            Image.fromarray(n_u8, "RGB"),
            Image.fromarray(mreo_u8[..., :3], "RGB"),
            Image.fromarray(np.repeat(bc_u8[..., 3:4], 3, axis=-1), "RGB"),
        ]
        for ci, im in enumerate(imgs):
            x_img = pad + ci * (tile + pad)
            canvas.paste(im.resize((tile, tile), Image.Resampling.LANCZOS), (x_img, y_img))

    canvas.save(QA_OUT)
    print(f"[OK] Saved QA contact sheet -> {QA_OUT}")


def main() -> int:
    assert len(FINISH_SPECS) == 32, f"Expected 32 finishes, got {len(FINISH_SPECS)}"
    iron_bc = _load_rgb(IRON_DIR / "T_FF_WroughtIron_BaseColor.png", SIZE)
    iron_n = _load_rgb(IRON_DIR / "T_FF_WroughtIron_NormalDX.png", SIZE)
    iron_orm = _load_rgb(IRON_DIR / "T_FF_WroughtIron_ORM.png", SIZE)

    qa_slugs = {
        "Wood_Redwood",
        "Wood_WarmOak",
        "Stone_BurnishedMarble",
        "Stone_ObsidianAshlar",
        "Metal_Damascus",
        "Metal_SunGold",
    }
    qa_samples: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}

    for idx, spec in enumerate(FINISH_SPECS, start=1):
        bc_u8, n_u8, mreo_u8 = _generate_one(spec, iron_bc, iron_n, iron_orm)
        if spec.slug in qa_slugs:
            qa_samples[spec.slug] = (bc_u8, n_u8, mreo_u8)
        if idx % 8 == 0 or idx == len(FINISH_SPECS):
            print(f"  [{idx}/{len(FINISH_SPECS)}] Generated {spec.slug}")

    _write_manifest()
    _write_qa_sheet(qa_samples)
    print(f"[OK] Generated all {len(FINISH_SPECS)} pipe finish PBR atlases -> {OUT_ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
