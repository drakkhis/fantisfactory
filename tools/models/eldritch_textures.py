#!/usr/bin/env python3
"""Build 4K MM_Creature PBR + EmissiveMask texture set for SK_FF_EldritchHorror.

Inputs (from img2mesh --save-maps --normal-format dx):
  assets/exports/eldritch_horror/raw/star_eater_mantle_{BaseColor,Normal,Roughness,Metallic,AO}.png

Outputs (4096x4096, UE5 /Game/FactoryGame/MasterMaterials/MM_Creature layout):
  assets/exports/eldritch_horror/textures/
    T_FF_EldritchHorror_BaseColor.png       4096 sRGB (boosted glowing eyes & crimson-violet veins)
    T_FF_EldritchHorror_NormalDX.png        4096 DirectX (-Y) normal map
    T_FF_EldritchHorror_AOMasks.png         4096 RGBA linear (R=AO, G=0, B=0, A=255)
    T_FF_EldritchHorror_Refl.png            4096 RGBA linear (R=Metallic, G=Roughness, B=EmissiveMask, A=255)
    T_FF_EldritchHorror_EmissivePreview.png 1024 visual QA preview of masked glow regions
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

Image.MAX_IMAGE_PIXELS = None

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "assets" / "exports" / "eldritch_horror" / "raw"
OUT_DIR = REPO_ROOT / "assets" / "exports" / "eldritch_horror" / "textures"
TARGET_SIZE = 4096


def load_resized(path: Path, mode: str, size: int) -> Image.Image:
    im = Image.open(path).convert(mode)
    if im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    return im


def rgb_to_hsv_np(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Vectorized RGB [0..1] -> HSV (H in [0..360), S in [0..1], V in [0..1])."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin

    h = np.zeros_like(cmax)
    nz = delta > 1e-5
    r_dom = nz & (cmax == r)
    g_dom = nz & (cmax == g) & (~r_dom)
    b_dom = nz & (~r_dom) & (~g_dom)

    h[r_dom] = (60.0 * (((g[r_dom] - b[r_dom]) / delta[r_dom]) % 6.0))
    h[g_dom] = (60.0 * (((b[g_dom] - r[g_dom]) / delta[g_dom]) + 2.0))
    h[b_dom] = (60.0 * (((r[b_dom] - g[b_dom]) / delta[b_dom]) + 4.0))
    h = np.mod(h, 360.0)

    s = np.where(cmax > 1e-5, delta / np.maximum(cmax, 1e-5), 0.0)
    return h, s, cmax


def extract_emissive_mask(bc_rgb: np.ndarray, sat_min: float = 0.28, val_min: float = 0.28) -> np.ndarray:
    """Isolate glowing crimson/magenta/violet eyes, bioluminescent wing veins, and bright gold runes.

    Strictly excludes dark obsidian chitin (low V / cool desaturated indigo) and desaturated pale bone
    (low S warm ivory) so ONLY intentional eldritch glow features emit light in UE5.
    """
    h, s, v = rgb_to_hsv_np(bc_rgb)

    # 1. Crimson / Magenta / Violet glow (eyes + bioluminescent wing veins):
    #    Hue in [268..360] or [0..18] (red-magenta-violet), distinctly saturated & luminous
    is_crimson_violet_hue = (h >= 268.0) | (h <= 18.0)
    cv_sat = np.clip((s - sat_min) / 0.26, 0.0, 1.0)
    cv_val = np.clip((v - val_min) / 0.34, 0.0, 1.0)
    # Require red channel stronger than green so desaturated skin/bone never triggers
    red_over_green = np.clip((bc_rgb[..., 0] - bc_rgb[..., 1] - 0.06) / 0.14, 0.0, 1.0)
    cv_mask = np.where(is_crimson_violet_hue, cv_sat * cv_val * red_over_green, 0.0)

    # 2. Hot luminous eye cores (near-white pink/magenta centers inside glowing eyes)
    #    Very high luminance (>0.74) with magenta/pink bias (R > G and B > G*0.92)
    hot_core = (
        np.clip((v - 0.72) / 0.20, 0.0, 1.0)
        * np.clip((bc_rgb[..., 0] - bc_rgb[..., 1] - 0.03) / 0.10, 0.0, 1.0)
        * np.clip((bc_rgb[..., 2] - bc_rgb[..., 1] * 0.90) / 0.12, 0.0, 1.0)
    )

    # 3. Subtle glowing tarnished-gold rune scars on wings (strictly saturated warm gold, not pale bone)
    is_gold_hue = (h >= 28.0) & (h <= 52.0)
    gold_mask = np.where(
        is_gold_hue,
        np.clip((s - 0.44) / 0.24, 0.0, 1.0) * np.clip((v - 0.46) / 0.30, 0.0, 1.0) * 0.55,
        0.0,
    )

    mask = np.clip(np.maximum(np.maximum(cv_mask, hot_core), gold_mask), 0.0, 1.0)

    # Slight smooth feathering so 4K emissive veins anti-alias cleanly across mipmaps
    mask_u8 = (mask * 255.0).astype(np.uint8)
    mask_img = Image.fromarray(mask_u8, mode="L").filter(ImageFilter.GaussianBlur(radius=1.2))
    mask_f = np.asarray(mask_img, dtype=np.float32) / 255.0
    # Boost strong regions cleanly toward 1.0 while suppressing faint noise (<0.08)
    mask_f = np.where(mask_f < 0.08, 0.0, np.clip((mask_f - 0.08) / 0.65, 0.0, 1.0))
    return mask_f


def main() -> None:
    parser = argparse.ArgumentParser(description="Pack 4K MM_Creature PBR maps for SK_FF_EldritchHorror.")
    parser.add_argument("--stem", default="star_eater_mantle", help="Input map filename stem inside raw dir.")
    parser.add_argument("--size", type=int, default=TARGET_SIZE, help="Output resolution (default 4096).")
    parser.add_argument("--sat-min", type=float, default=0.36, help="Min HSV saturation for crimson/violet glow.")
    parser.add_argument("--val-min", type=float, default=0.34, help="Min HSV value for crimson/violet glow.")
    parser.add_argument("--flip-normal-y", action="store_true", help="Flip Normal Green channel (only if input is GL).")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    s = args.size

    bc_path = RAW_DIR / f"{args.stem}_BaseColor.png"
    n_path = RAW_DIR / f"{args.stem}_Normal.png"
    r_path = RAW_DIR / f"{args.stem}_Roughness.png"
    m_path = RAW_DIR / f"{args.stem}_Metallic.png"
    ao_path = RAW_DIR / f"{args.stem}_AO.png"

    for p in (bc_path, n_path, r_path, m_path, ao_path):
        if not p.is_file():
            raise FileNotFoundError(f"Missing required raw texture map: {p}")

    # 1. BaseColor + Emissive Mask extraction
    bc_img = load_resized(bc_path, "RGB", s)
    bc_f = np.asarray(bc_img, dtype=np.float32) / 255.0
    em_mask = extract_emissive_mask(bc_f, sat_min=args.sat_min, val_min=args.val_min)

    # Gently enrich glowing eye & vein chroma/brightness in BaseColor so MM_Creature emissive pops cleanly in daylight
    em3 = em_mask[..., None]
    vivid_target = np.clip(bc_f * np.array([1.35, 0.92, 1.28], dtype=np.float32) + np.array([0.08, 0.0, 0.06], dtype=np.float32), 0.0, 1.0)
    bc_out = np.clip(bc_f * (1.0 - 0.65 * em3) + vivid_target * (0.65 * em3), 0.0, 1.0)
    Image.fromarray((bc_out * 255.0).astype(np.uint8), mode="RGB").save(OUT_DIR / "T_FF_EldritchHorror_BaseColor.png")

    # 2. NormalDX (img2mesh --normal-format dx already outputs DirectX -Y)
    n_arr = np.asarray(load_resized(n_path, "RGB", s), dtype=np.uint8).copy()
    if args.flip_normal_y:
        n_arr[..., 1] = 255 - n_arr[..., 1]
    Image.fromarray(n_arr, mode="RGB").save(OUT_DIR / "T_FF_EldritchHorror_NormalDX.png")

    # 3. AO, Roughness, Metallic -> MM_Creature AOMasks + Refl
    ao_u8 = np.asarray(load_resized(ao_path, "L", s), dtype=np.uint8)
    rough_raw = np.asarray(load_resized(r_path, "L", s), dtype=np.int32)
    # Keep obsidian chitin & pale bone subtly satin (not plastic-wet): floor at 0.38 (97), ceiling at 0.90 (230)
    rough_u8 = np.clip((rough_raw * 0.72 + 56).astype(np.int32), 97, 230).astype(np.uint8)
    metal_u8 = np.asarray(load_resized(m_path, "L", s), dtype=np.uint8)
    em_u8 = (em_mask * 255.0).astype(np.uint8)

    zero = np.zeros_like(ao_u8)
    full = np.full_like(ao_u8, 255)

    # MM_Creature: TX_AOMasks -> R=AO, G=0, B=0, A=255
    Image.fromarray(np.dstack([ao_u8, zero, zero, full]), mode="RGBA").save(OUT_DIR / "T_FF_EldritchHorror_AOMasks.png")
    # MM_Creature: TX_Relf -> R=Metallic, G=Roughness, B=EmissiveMask, A=255
    Image.fromarray(np.dstack([metal_u8, rough_u8, em_u8, full]), mode="RGBA").save(OUT_DIR / "T_FF_EldritchHorror_Refl.png")

    # 4. Visual QA preview of emissive regions (1024px)
    preview = np.clip(bc_out * em3 * 1.4, 0.0, 1.0)
    preview_img = Image.fromarray((preview * 255.0).astype(np.uint8), mode="RGB").resize((1024, 1024), Image.LANCZOS)
    preview_img.save(OUT_DIR / "T_FF_EldritchHorror_EmissivePreview.png")

    em_pct = float((em_mask > 0.15).mean() * 100.0)
    print(
        f"[EldritchTextures] Wrote 4x {s}x{s} MM_Creature maps to {OUT_DIR}\n"
        f"  AO mean={ao_u8.mean():.1f}, Rough mean={rough_u8.mean():.1f}, Metal mean={metal_u8.mean():.1f}\n"
        f"  EmissiveMask active pixels (>0.15) = {em_pct:.2f}% (max={em_u8.max()})"
    )


if __name__ == "__main__":
    main()
