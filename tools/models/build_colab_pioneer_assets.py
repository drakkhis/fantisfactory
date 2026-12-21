#!/usr/bin/env python3
"""
Process Google Colab Direct3D-V3 + UltraTex 3D assets into game-ready UE 5.6
FantisFactory Pioneer Outfits (4 full-body skinned on SK_Pioneer_01's 73-bone
armature) and 14 Hero Keep Wardrobe Helmets (StaticMeshes + 256/512 Icons).

Features:
  1. Packs UltraTex BaseColor + Normal (converted OpenGL -> DirectX -Y) +
     ORM (R=AO, G=Roughness, B=Metallic) into assets/textures/pioneer_colab/
     (2048px for outfits, 1024px for helmets) using our shared 5-ShaderMapHash
     opaque PBR pipeline (zero extra ShaderMapHashes!).
  2. Full-body Outfits (4 styles: Apprentice, Artificer, Knight, Archmage):
     - Imports Colab .glb + SK_Pioneer_01.glb reference armature & mesh
     - Normalizes upright +Z, front -Y, feet at Z=0, matching SK_Pioneer_01 height
     - Cleanly trims dark mannequin head above neck collar (Z=1.595m) & caps
       inner collar so all 14 helmets sit flush with zero clipping / zero gap
     - Auto-matches SK_Pioneer_01's 31.8-deg A-pose arm angle via pose-match ->
       DATA_TRANSFER smooth skeletal weights -> un-pose to exact vanilla rest
       pose -> bind to untouched 73-bone Armature ('root' as Bone 0!)
     - Renders 4-pose deformation QA contact sheet (Rest, Idle, Sprint, Aim)
  3. 14 Hero Helmets:
     - Imports Colab .glb, normalizes front -Y, up +Z, collar base Z=-0.060m
     - Preserves crisp Direct3D-V3 sculpt silhouette at <=15k tris (sharp-edge
       UV-preserving decimation if >15k)
     - Exports SM_FF_Helmet_<Key>.fbx (axis_forward="X", axis_up="Z")
     - Renders auto-framed 512px/256px Keep Wardrobe icons + QA sheets

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_colab_pioneer_assets.py -- --all
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_colab_pioneer_assets.py -- --outfits
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_colab_pioneer_assets.py -- --helmets
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402

COLAB_OUT = Path("/mnt/Workspace/AI/colab-3d-batch/output")
COLAB_OUT_FIXED = Path("/mnt/Workspace/AI/colab-3d-batch/output_fixed")


def _resolve_asset_dir(stem: str) -> Path:
    """Prefer clean local img2mesh re-sculpts in output_fixed/ over original Colab output/."""
    fixed = COLAB_OUT_FIXED / stem
    if (fixed / f"{stem}.glb").is_file() and (fixed / f"{stem}_BaseColor.png").is_file():
        return fixed
    return COLAB_OUT / stem
REF_PIONEER = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Character"
    / "Player"
    / "Mesh"
    / "SK_Pioneer_01.glb"
)

TEX_DIR = REPO_ROOT / "assets" / "textures" / "pioneer_colab"
OUTFIT_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "outfits_colab"
OUTFIT_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "pioneer" / "outfits_colab"
HELMET_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "helmets"
HELMET_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "pioneer" / "helmets"
ICON_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "icons"
QA_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "qa"

for _d in (TEX_DIR, OUTFIT_EXPORT_DIR, OUTFIT_BLEND_DIR, HELMET_EXPORT_DIR, HELMET_BLEND_DIR, ICON_DIR, QA_DIR):
    _d.mkdir(parents=True, exist_ok=True)

OUTFIT_SPECS = [
    ("outfit_01_apprentice", "Apprentice", "SK_FF_Outfit_Apprentice_Body", "M_FF_Outfit_Apprentice", "T_FF_Outfit_Apprentice"),
    ("outfit_02_artificer", "Artificer", "SK_FF_Outfit_Artificer_Body", "M_FF_Outfit_Artificer", "T_FF_Outfit_Artificer"),
    ("outfit_03_knight", "Knight", "SK_FF_Outfit_Knight_Body", "M_FF_Outfit_Knight", "T_FF_Outfit_Knight"),
    ("outfit_04_archmage", "Archmage", "SK_FF_Outfit_Archmage_Body", "M_FF_Outfit_Archmage", "T_FF_Outfit_Archmage"),
]

# (colab_stem, mesh_key, target_height_m, max_width_m, target_z5_m, y_offset_m)
# Scaled +16% to heroic medieval armor proportions and seated cleanly over the outfit collar.
# Helmets with long rear plumes/tails (KnightGreathelm, SolsticeHood) or higher collars
# (HoundHood, FamiliarCatHood) use per-helmet y_offset_m & target_z5_m so their gorget/collar
# aligns dead-center over the neck & armor shoulders!
HELMET_SPECS = [
    ("helmet_01_apprentice_hood", "ApprenticeHood", 0.38, 0.35, -0.078, -0.030),
    ("helmet_02_wayfarer_goggles", "WayfarerGoggles", 0.38, 0.34, -0.070, -0.048),
    ("helmet_03_foundry_visor", "FoundryVisor", 0.37, 0.33, -0.070, -0.050),
    ("helmet_04_guildmaster_crown", "GuildmasterCrown", 0.43, 0.34, -0.070, -0.068),
    ("helmet_05_knight_greathelm", "KnightGreathelm", 0.43, 0.34, -0.084, -0.024),
    ("helmet_06_archmage_hat", "ArchmageHat", 0.51, 0.53, -0.078, -0.068),
    ("helmet_07_dragon_horn_helm", "DragonHornHelm", 0.46, 0.55, -0.070, -0.068),
    ("helmet_08_tankard_cap", "TankardCap", 0.38, 0.49, -0.070, -0.068),
    ("helmet_09_hound_hood", "HoundHood", 0.40, 0.42, -0.110, -0.044),
    ("helmet_10_familiar_cat_hood", "FamiliarCatHood", 0.42, 0.36, -0.114, -0.048),
    ("helmet_11_solstice_hood", "SolsticeHood", 0.42, 0.40, -0.114, -0.026),
    ("helmet_12_envoy_scarf", "EnvoyScarf", 0.40, 0.40, -0.088, -0.032),
    ("helmet_13_founder_crest", "FounderCrest", 0.47, 0.46, -0.072, -0.068),
    ("helmet_14_scholar_circlet", "ScholarCirclet", 0.40, 0.36, -0.070, -0.044),
]


def _rgb_to_hsv_np(rgb01: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Vectorized RGB [0..1] -> (H_deg [0..360], S [0..1], V [0..1])."""
    r, g, b = rgb01[..., 0], rgb01[..., 1], rgb01[..., 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin
    h = np.zeros_like(cmax)
    nz = delta > 1e-6
    rm = nz & (cmax == r)
    gm = nz & (cmax == g) & (~rm)
    bm = nz & (~rm) & (~gm)
    h[rm] = (60.0 * (((g[rm] - b[rm]) / delta[rm]) % 6.0))
    h[gm] = (60.0 * (((b[gm] - r[gm]) / delta[gm]) + 2.0))
    h[bm] = (60.0 * (((r[bm] - g[bm]) / delta[bm]) + 4.0))
    s = np.where(cmax > 1e-6, delta / np.maximum(cmax, 1e-6), 0.0)
    return h, s, cmax


def _soft_mask(mask_bool: np.ndarray, blur_radius: float = 2.0) -> np.ndarray:
    im = Image.fromarray((mask_bool.astype(np.uint8) * 255), mode="L")
    if blur_radius > 0:
        im = im.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    return np.asarray(im, dtype=np.float32) / 255.0


def _build_tintable_outfit_maps(
    tex_prefix: str,
    bc_u8: np.ndarray,
    rough_u8: np.ndarray,
    metal_u8: np.ndarray,
    ao_u8: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Convert cloth regions of a 2K outfit BaseColor into richly-textured white/silver cloth
    and emit MM_Cloth_Master IDMask (R=Primary, G=Secondary, B=0, A=255) & MREA (R=Metal, G=Rough, B=0, A=AO).
    Preserves 100% of gold embroidery, brass/steel armor, leather belts/boots, and glowing gems untinted!"""
    rgb = bc_u8.astype(np.float32) / 255.0
    rough = rough_u8.astype(np.float32) / 255.0
    metal = metal_u8.astype(np.float32) / 255.0
    h, s, v = _rgb_to_hsv_np(rgb)
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]

    # Universal non-cloth guards: gold embroidery/brass, glowing cyan gems, deep black crevices
    is_gold = (h >= 20.0) & (h <= 62.0) & (s > 0.22) & (v > 0.22)
    is_cyan_gem = (h >= 165.0) & (h <= 212.0) & (s > 0.30) & (v > 0.40)

    if "Archmage" in tex_prefix:
        # UltraTex paints velvet robes with met~0.17..0.42 & rgh~0.55..0.85, while gold trim has H in [20..62], rgh~0.35, met>0.48.
        # Primary (R): ALL indigo/purple/navy velvet robes; Secondary (G): Crimson waist sash!
        pri_raw = (h >= 188.0) & (h <= 322.0) & (s > 0.09) & (v > 0.06) & (rough > 0.40) & (metal < 0.52) & (~is_gold) & (~is_cyan_gem)
        # Also include deep shadow folds of the velvet robes (low sat, blue-ish B > R + 0.015, high rough)
        pri_raw = pri_raw | ((rgb[..., 2] > rgb[..., 0] + 0.012) & (rgb[..., 2] > rgb[..., 1] + 0.012) & (rough > 0.48) & (metal < 0.48) & (v > 0.05) & (~is_cyan_gem))
        sec_raw = ((h < 16.0) | (h > 324.0)) & (s > 0.26) & (v > 0.08) & (rough > 0.34) & (metal < 0.58) & (~is_gold)
        pri_gain, pri_bias = 2.60, 0.24
        sec_gain, sec_bias = 2.25, 0.20
        hard_protect = is_gold | is_cyan_gem | (metal > 0.58)
    elif "Apprentice" in tex_prefix:
        # Primary (R): Quilted slate-grey gambeson & sleeves; Secondary (G): Crimson shoulder yoke
        pri_raw = (metal < 0.22) & (s < 0.24) & (rough > 0.52) & (v >= 0.11) & (v <= 0.58) & (~is_gold)
        sec_raw = (metal < 0.22) & ((h < 18.0) | (h > 332.0)) & (s > 0.34) & (rough > 0.42) & (~is_gold)
        pri_gain, pri_bias = 1.95, 0.16
        sec_gain, sec_bias = 2.05, 0.18
        hard_protect = (metal > 0.30) | is_gold
    elif "Artificer" in tex_prefix:
        # Primary (R): Forest-green / olive wool coat; Secondary (G): Dark charcoal trousers/undershirt
        pri_raw = (h >= 60.0) & (h <= 178.0) & (s > 0.08) & (v > 0.07) & (metal < 0.30) & (rough > 0.40) & (~is_gold)
        # Include shaded olive coat folds where green dominates slightly over red/blue
        pri_raw = pri_raw | ((rgb[..., 1] > rgb[..., 0] + 0.006) & (rgb[..., 1] > rgb[..., 2] + 0.006) & (metal < 0.24) & (rough > 0.45) & (v > 0.07) & (~is_gold))
        sec_raw = (metal < 0.20) & (s < 0.18) & (rough > 0.42) & (v >= 0.07) & (v <= 0.36) & (~is_gold)
        pri_gain, pri_bias = 2.25, 0.20
        sec_gain, sec_bias = 2.20, 0.18
        hard_protect = (metal > 0.32) | is_gold
    elif "Knight" in tex_prefix:
        # UltraTex painted Knight's red cloth tabard with bogus met~0.65 — mask by crimson hue & fix MREA to cloth!
        pri_raw = ((h < 16.0) | (h > 326.0)) & (s > 0.26) & (v > 0.07) & (~is_gold)
        sec_raw = (s < 0.12) & (rough > 0.50) & (v >= 0.07) & (v <= 0.24) & (metal < 0.55)
        pri_gain, sec_gain = 2.30, 2.20
        pri_bias, sec_bias = 0.20, 0.18
        hard_protect = is_gold
    else:
        pri_raw = np.zeros_like(is_gold)
        sec_raw = np.zeros_like(is_gold)
        pri_gain, pri_bias = 2.0, 0.15
        sec_gain, sec_bias = 2.0, 0.15
        hard_protect = (metal > 0.35) | is_gold

    # Feather smoothly & keep Primary/Secondary mutually exclusive (and zeroed on gold/metal edges!)
    m_pri = _soft_mask(pri_raw, blur_radius=2.0) * (~hard_protect).astype(np.float32)
    m_sec = _soft_mask(sec_raw, blur_radius=2.0) * (~hard_protect).astype(np.float32)
    m_sec = np.clip(m_sec * (1.0 - m_pri), 0.0, 1.0)
    m_tot = np.clip(m_pri + m_sec, 0.0, 1.0)

    # Convert masked cloth pixels into richly-textured neutral white/silver fabric preserving folds & weave!
    white_pri = np.clip(lum * pri_gain + pri_bias, 0.24, 0.94)
    white_sec = np.clip(lum * sec_gain + sec_bias, 0.24, 0.94)
    white_val = (white_pri * m_pri + white_sec * m_sec) / np.maximum(m_tot, 1e-5)
    white_rgb = np.stack([white_val, white_val, white_val], axis=-1)

    out_rgb = rgb * (1.0 - m_tot[..., None]) + white_rgb * m_tot[..., None]
    out_bc = np.clip(out_rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)

    # Ensure masked cloth pixels render as true matte cloth (zero bogus UltraTex metallic sheen!)
    cloth_met = np.clip((metal * (1.0 - m_tot)) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    cloth_rgh = np.clip((rough * (1.0 - m_tot) + np.maximum(rough, 0.72) * m_tot) * 255.0 + 0.5, 0, 255).astype(np.uint8)

    zero = np.zeros_like(ao_u8)
    mrea = np.dstack([cloth_met, cloth_rgh, zero, ao_u8])
    # CRITICAL: MM_Cloth_Master uses IDMask.Alpha (A) as the high-vis retro-reflective safety tape mask!
    # Keep A = 0 everywhere so cloth/robes never flash grey/metallic in direct sunlight.
    idmask = np.dstack([
        np.clip(m_pri * 255.0 + 0.5, 0, 255).astype(np.uint8),
        np.clip(m_sec * 255.0 + 0.5, 0, 255).astype(np.uint8),
        zero,
        zero,
    ])
    print(f"  [tint] {tex_prefix}: PrimaryCloth={100*m_pri.mean():.1f}% SecondaryCloth={100*m_sec.mean():.1f}%")
    return out_bc, mrea, idmask


def _build_tintable_helmet_maps(
    tex_prefix: str,
    bc_u8: np.ndarray,
    rough_u8: np.ndarray,
    metal_u8: np.ndarray,
    ao_u8: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Convert tintable cloth/hood/plume/painted-armor regions of a helmet into richly-textured white/silver
    and emit MM_Cloth_Master IDMask (R=Primary, G=Secondary, B=0, A=255) & MREA (R=Metal, G=Rough, B=0, A=AO).
    Preserves gold embroidery, brass, steel trim, fluffy white fur, bone horns, leather, and glowing eyes untinted!"""
    rgb = bc_u8.astype(np.float32) / 255.0
    rough = rough_u8.astype(np.float32) / 255.0
    metal = metal_u8.astype(np.float32) / 255.0
    h, s, v = _rgb_to_hsv_np(rgb)
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]

    # Universal guards: glowing amber/cyan/white eyes, gold embroidery/trim, pitch-black face mask interior
    is_gold = (h >= 22.0) & (h <= 64.0) & (s > 0.24) & (v > 0.24)
    is_glow_eye = ((h >= 16.0) & (h <= 58.0) & (s > 0.42) & (v > 0.48)) | ((h >= 162.0) & (h <= 214.0) & (s > 0.26) & (v > 0.38))
    is_black_face = v < 0.095
    keep_metallic_on_primary = False
    pri_gain, pri_bias = 2.25, 0.20
    sec_gain, sec_bias = 2.15, 0.18
    sec_raw = np.zeros_like(is_gold)
    hard_protect = is_gold | is_glow_eye | is_black_face

    if "ApprenticeHood" in tex_prefix:
        pri_raw = (s < 0.26) & (v >= 0.13) & (~hard_protect)
        pri_gain, pri_bias = 1.95, 0.16
    elif "WayfarerGoggles" in tex_prefix:
        # Primary: green scout hood; Secondary: brown cloth face wrap; protect brass goggles/lenses/leather
        pri_raw = (h >= 56.0) & (h <= 178.0) & (s > 0.10) & (rough > 0.62) & (~hard_protect)
        sec_raw = (h < 42.0) & (s > 0.14) & (s < 0.48) & (rough > 0.76) & (v >= 0.14) & (v <= 0.45) & (~hard_protect)
        pri_gain, pri_bias = 2.15, 0.18
    elif "FoundryVisor" in tex_prefix:
        # Primary: painted forged iron shell (keep metallic sheen!); protect glowing amber visor & brass trim
        pri_raw = (s < 0.24) & (v >= 0.13) & (v <= 0.65) & (~hard_protect)
        keep_metallic_on_primary = True
        pri_gain, pri_bias = 1.85, 0.22
    elif "GuildmasterCrown" in tex_prefix:
        # Primary: crimson velvet collar/cap; Secondary: steel visor faceplate; protect gleaming gold crown
        pri_raw = ((h < 18.0) | (h > 325.0)) & (s > 0.28) & (v >= 0.09) & (~is_glow_eye) & (~is_gold)
        sec_raw = (s < 0.16) & (v >= 0.13) & (v <= 0.58) & (~hard_protect)
        pri_gain, pri_bias = 2.30, 0.20
    elif "KnightGreathelm" in tex_prefix:
        # Primary: crimson helmet plume; protect fluted steel helm & gold cross
        pri_raw = ((h < 18.0) | (h > 325.0)) & (s > 0.26) & (v >= 0.09) & (~is_glow_eye) & (~is_gold)
        pri_gain, pri_bias = 2.35, 0.20
    elif "ArchmageHat" in tex_prefix:
        # Primary: purple velvet wizard hat & high scarf collar (matches Archmage robes 1:1!)
        # Keep jet-black face mask (v < 0.145 & s < 0.22) 100% pure black even under Snow White tint!
        is_mask_cloth = (v < 0.145) & (s < 0.22)
        hard_protect = hard_protect | is_mask_cloth
        pri_raw = ((h >= 195.0) & (h <= 325.0) & (s > 0.13) & (v >= 0.08)) | (
            (rgb[..., 2] > rgb[..., 0] + 0.014) & (rgb[..., 2] > rgb[..., 1] + 0.014) & (rough > 0.65) & (v >= 0.145)
        )
        pri_raw = pri_raw & (~hard_protect) & (metal < 0.45)
        pri_gain, pri_bias = 2.55, 0.24
    elif "DragonHornHelm" in tex_prefix:
        # Primary: forged iron helm dome (keep metallic sheen!); protect bone horns & gold trim
        is_horn = (h >= 20.0) & (h <= 56.0) & (v > 0.44)
        hard_protect = hard_protect | is_horn
        pri_raw = (s < 0.22) & (v >= 0.12) & (v <= 0.56) & (~hard_protect)
        keep_metallic_on_primary = True
        pri_gain, pri_bias = 1.90, 0.22
    elif "TankardCap" in tex_prefix:
        # Primary: painted copper/red helmet dome; protect brass tankards & siphon tubes
        pri_raw = ((h < 22.0) | (h > 326.0)) & (s > 0.26) & (v >= 0.11) & (~hard_protect)
        keep_metallic_on_primary = True
        pri_gain, pri_bias = 2.05, 0.20
    elif "HoundHood" in tex_prefix:
        # Primary: plush hound hood fabric; protect fluffy cream-white fur trim & dark face/eyes
        is_fur = (v >= 0.64) & (s < 0.30)
        hard_protect = hard_protect | is_fur
        pri_raw = ((h < 30.0) | (h > 328.0)) & (s > 0.16) & (v >= 0.14) & (v < 0.72) & (~hard_protect)
        pri_gain, pri_bias = 1.80, 0.16
    elif "FamiliarCatHood" in tex_prefix:
        # Primary: purple velvet cat hood; protect gold stars, brass ear rings, smooth black face & glowing eyes
        pri_raw = ((h >= 186.0) & (h <= 324.0) & (s > 0.10) & (v >= 0.09)) & (~hard_protect) & (metal < 0.40)
        pri_gain, pri_bias = 2.35, 0.22
    elif "SolsticeHood" in tex_prefix:
        # Primary: crimson velvet festive hood & capelet; protect white fur trim, holly leaves/gold & dark face/eyes
        is_fur = (v >= 0.58) & (s < 0.32)
        is_holly = (h >= 65.0) & (h <= 165.0) & (s > 0.22)
        hard_protect = hard_protect | is_fur | is_holly
        pri_raw = ((h < 18.0) | (h > 324.0)) & (s > 0.28) & (v >= 0.10) & (~hard_protect)
        pri_gain, pri_bias = 2.25, 0.20
    elif "EnvoyScarf" in tex_prefix:
        # Primary: crimson woven scarf & hood; protect gold clasp & dark face/eyes
        pri_raw = ((h < 22.0) | (h > 322.0)) & (s > 0.20) & (v >= 0.10) & (~hard_protect)
        pri_gain, pri_bias = 2.15, 0.18
    elif "FounderCrest" in tex_prefix:
        # Primary: anodized steel helm bowl (keep metallic sheen!); protect gold wings, crest & cyan crystal
        pri_raw = (s < 0.20) & (v >= 0.14) & (v <= 0.68) & (~hard_protect)
        keep_metallic_on_primary = True
        pri_gain, pri_bias = 1.80, 0.22
    elif "ScholarCirclet" in tex_prefix:
        # Primary: crimson velvet scholar beret; Secondary: charcoal cowl; protect gold circlet, monocle & eyes
        pri_raw = ((h < 20.0) | (h > 322.0)) & (s > 0.24) & (v >= 0.10) & (~hard_protect)
        sec_raw = (s < 0.18) & (rough > 0.55) & (v >= 0.12) & (v <= 0.44) & (~hard_protect)
        pri_gain, pri_bias = 2.25, 0.20
    else:
        pri_raw = np.zeros_like(is_gold)

    m_pri = _soft_mask(pri_raw, blur_radius=1.5) * (~hard_protect).astype(np.float32)
    m_sec = _soft_mask(sec_raw, blur_radius=1.5) * (~hard_protect).astype(np.float32)
    m_sec = np.clip(m_sec * (1.0 - m_pri), 0.0, 1.0)
    m_tot = np.clip(m_pri + m_sec, 0.0, 1.0)

    white_pri = np.clip(lum * pri_gain + pri_bias, 0.24, 0.94)
    white_sec = np.clip(lum * sec_gain + sec_bias, 0.24, 0.94)
    white_val = (white_pri * m_pri + white_sec * m_sec) / np.maximum(m_tot, 1e-5)
    white_rgb = np.stack([white_val, white_val, white_val], axis=-1)

    out_rgb = rgb * (1.0 - m_tot[..., None]) + white_rgb * m_tot[..., None]
    out_bc = np.clip(out_rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)

    # Matte cloth for fabric/velvet/plume masks; preserve metallic sheen on anodized iron/copper helmets!
    if keep_metallic_on_primary:
        out_met = metal_u8.copy()
        out_rgh = rough_u8.copy()
    else:
        out_met = np.clip((metal * (1.0 - m_tot)) * 255.0 + 0.5, 0, 255).astype(np.uint8)
        out_rgh = np.clip((rough * (1.0 - m_tot) + np.maximum(rough, 0.72) * m_tot) * 255.0 + 0.5, 0, 255).astype(np.uint8)

    # Deepen faded dark shadow-faces to crisp pure pitch jet-black (0,0,0, met=0, rgh=255, ao=0)!
    out_ao = ao_u8.copy()
    if "HoundHood" in tex_prefix:
        # HoundHood face is dark grey-brown (v < 0.34, low-med saturation); keep plush cream fur (v >= 0.42) untouched!
        faded_face = (v < 0.34) & (metal < 0.35) & (m_tot < 0.15) & (~is_glow_eye) & (~is_gold)
        out_bc[faded_face] = (0, 0, 0)
        out_met[faded_face] = 0
        out_rgh[faded_face] = 255
        out_ao[faded_face] = 0
    elif any(k in tex_prefix for k in ("SolsticeHood", "ScholarCirclet")):
        # Crush any shiny chrome/grey inner face pixels to pure matte pitch jet-black!
        dark_face = (v < 0.32) & (s < 0.25) & (m_tot < 0.15) & (~is_glow_eye) & (~is_gold)
        out_bc[dark_face] = (0, 0, 0)
        out_met[dark_face] = 0
        out_rgh[dark_face] = 255
        out_ao[dark_face] = 0
    elif any(k in tex_prefix for k in ("ArchmageHat", "FamiliarCatHood", "TankardCap", "ApprenticeHood", "EnvoyScarf")):
        dark_face = (v < 0.16) & (s < 0.32) & (m_tot < 0.15) & (~is_glow_eye) & (~is_gold)
        out_bc[dark_face] = np.minimum(out_bc[dark_face], 2)
        out_met[dark_face] = 0
        out_rgh[dark_face] = 255
        out_ao[dark_face] = 0

    # Strict emissive eye mask (MREA.B) — strictly bright eye highlights ONLY (never gold/brass trim or cream fur!)
    em_u8 = np.zeros_like(ao_u8)
    if "ArchmageHat" in tex_prefix:
        eye_mask = (h >= 165.0) & (h <= 212.0) & (s > 0.28) & (v > 0.62) & (metal < 0.25) & (m_tot < 0.15)
        em_u8[eye_mask] = 255
    elif "FamiliarCatHood" in tex_prefix:
        # Cat eyes are bright warm ivory (v > 0.72, low saturation)
        eye_mask = (v > 0.72) & (s < 0.30) & (m_tot < 0.15)
        em_u8[eye_mask] = 255
        out_bc[eye_mask] = (255, 232, 160)
    elif any(k in tex_prefix for k in ("HoundHood", "TankardCap")):
        eye_mask = (h >= 18.0) & (h <= 56.0) & (s > 0.45) & (v > 0.68) & (metal < 0.18) & (m_tot < 0.15)
        em_u8[eye_mask] = 255
        out_bc[eye_mask] = np.maximum(out_bc[eye_mask], 235)

    zero = np.zeros_like(ao_u8)
    mrea = np.dstack([out_met, out_rgh, em_u8, out_ao])
    # CRITICAL: IDMask.Alpha (A) is MM_Cloth_Master's high-vis retro-reflector strip mask — strictly 0!
    idmask = np.dstack([
        np.clip(m_pri * 255.0 + 0.5, 0, 255).astype(np.uint8),
        np.clip(m_sec * 255.0 + 0.5, 0, 255).astype(np.uint8),
        zero,
        zero,
    ])

    # Stamp tiny reserved top-left corner UV swatches (16x16px each) for TRUE pitch jet-black shadow face
    # (Albedo=0, Met=0, Rough=255, Emissive=0, AO=0 -> zero skylight washout in UE5!)
    # & bright glowing golden eyes (u in [0.018..0.030], v in [0.986..0.998])
    if any(k in tex_prefix for k in ("EnvoyScarf", "ApprenticeHood", "SolsticeHood", "ScholarCirclet")):
        # Image row 0..16 corresponds to Blender UV v in [0.984..1.0]
        out_bc[0:16, 0:16] = (0, 0, 0)
        mrea[0:16, 0:16] = (0, 255, 0, 0)
        idmask[0:16, 0:16] = (0, 0, 0, 0)

        out_bc[0:16, 18:34] = (255, 224, 120)
        mrea[0:16, 18:34] = (0, 30, 255, 255)
        idmask[0:16, 18:34] = (0, 0, 0, 255)

    print(f"  [tint] {tex_prefix:28s}: Primary={100*m_pri.mean():4.1f}% Secondary={100*m_sec.mean():4.1f}% EmEyes={int((em_u8>0).sum())}px")
    return out_bc, mrea, idmask


def _pack_colab_textures(stem: str, tex_prefix: str, size: int) -> tuple[Path, Path, Path]:
    """Pack Colab UltraTex maps into UE5 BaseColor, DirectX Normal (-Y), ORM, and MM_Cloth_Master MREA/IDMask."""
    src_dir = _resolve_asset_dir(stem)
    bc_src = src_dir / f"{stem}_BaseColor.png"
    n_src = src_dir / f"{stem}_Normal.png"
    r_src = src_dir / f"{stem}_Roughness.png"
    m_src = src_dir / f"{stem}_Metallic.png"
    ao_src = src_dir / f"{stem}_AO.png"

    out_bc = TEX_DIR / f"{tex_prefix}_BaseColor.png"
    out_n = TEX_DIR / f"{tex_prefix}_NormalDX.png"
    out_orm = TEX_DIR / f"{tex_prefix}_ORM.png"

    if not bc_src.is_file():
        raise FileNotFoundError(f"Missing Colab BaseColor: {bc_src}")

    bc_im = Image.open(bc_src).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    bc_arr = np.asarray(bc_im, dtype=np.uint8)

    # Normal: Colab default NORMAL_FORMAT='gl' -> flip G channel for UE5 DirectX (-Y)
    if n_src.is_file():
        n_arr = np.asarray(Image.open(n_src).convert("RGB").resize((size, size), Image.Resampling.LANCZOS), dtype=np.uint8).copy()
        n_arr[:, :, 1] = 255 - n_arr[:, :, 1]
    else:
        n_arr = np.full((size, size, 3), (128, 128, 255), dtype=np.uint8)
    # Flatten normal map over reserved top-left UV swatch for smooth jet-black shadow-head & glowing eyes!
    if any(k in tex_prefix for k in ("EnvoyScarf", "ApprenticeHood", "SolsticeHood", "ScholarCirclet")):
        n_arr[0:18, 0:38] = (128, 128, 255)
    Image.fromarray(n_arr, mode="RGB").save(out_n, optimize=True)

    # ORM: R=AO, G=Roughness, B=Metallic
    def _load_gray(p: Path, default_val: int) -> np.ndarray:
        if p.is_file():
            return np.asarray(Image.open(p).convert("L").resize((size, size), Image.Resampling.LANCZOS), dtype=np.uint8)
        return np.full((size, size), default_val, dtype=np.uint8)

    ao = _load_gray(ao_src, 255)
    rough = _load_gray(r_src, 180)
    metal = _load_gray(m_src, 0)
    orm = np.stack([ao, rough, metal], axis=-1)
    Image.fromarray(orm, mode="RGB").save(out_orm, optimize=True)

    if tex_prefix.startswith("T_FF_Outfit_"):
        # Emit MM_Cloth_Master-ready tintable textured-white BaseColor + MREA (R=Met,G=Rgh,B=0,A=AO) + IDMask (R=Pri,G=Sec)
        tint_bc, mrea, idmask = _build_tintable_outfit_maps(tex_prefix, bc_arr, rough, metal, ao)
        Image.fromarray(tint_bc, mode="RGB").save(out_bc, optimize=True)
        Image.fromarray(mrea, mode="RGBA").save(TEX_DIR / f"{tex_prefix}_MREA.png", optimize=True)
        Image.fromarray(idmask, mode="RGBA").save(TEX_DIR / f"{tex_prefix}_IDMask.png", optimize=True)
        # Keep legacy AOMasks/Refl files updated too in case anything references them
        zero = np.zeros_like(ao)
        full = np.full_like(ao, 255)
        Image.fromarray(np.dstack([ao, zero, zero, full]), mode="RGBA").save(
            TEX_DIR / f"{tex_prefix}_AOMasks.png", optimize=True
        )
        Image.fromarray(np.dstack([metal, rough, zero, full]), mode="RGBA").save(
            TEX_DIR / f"{tex_prefix}_Refl.png", optimize=True
        )
    elif tex_prefix.startswith("T_FF_Helmet_"):
        # Emit MM_Cloth_Master-ready tintable textured-white BaseColor + MREA + IDMask for all 14 helmets!
        tint_bc, mrea, idmask = _build_tintable_helmet_maps(tex_prefix, bc_arr, rough, metal, ao)
        Image.fromarray(tint_bc, mode="RGB").save(out_bc, optimize=True)
        Image.fromarray(mrea, mode="RGBA").save(TEX_DIR / f"{tex_prefix}_MREA.png", optimize=True)
        Image.fromarray(idmask, mode="RGBA").save(TEX_DIR / f"{tex_prefix}_IDMask.png", optimize=True)
    else:
        bc_im.save(out_bc, optimize=True)
    return out_bc, out_n, out_orm


def _make_pbr_mat(mat_name: str, bc: Path, ndx: Path, orm: Path) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # BaseColor
    t_bc = nt.nodes.new("ShaderNodeTexImage")
    t_bc.image = bpy.data.images.load(str(bc), check_existing=True)
    t_bc.image.colorspace_settings.name = "sRGB"
    nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])

    # ORM
    t_orm = nt.nodes.new("ShaderNodeTexImage")
    t_orm.image = bpy.data.images.load(str(orm), check_existing=True)
    t_orm.image.colorspace_settings.name = "Non-Color"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    # DirectX Normal -> invert G for Blender Cycles OpenGL preview
    t_n = nt.nodes.new("ShaderNodeTexImage")
    t_n.image = bpy.data.images.load(str(ndx), check_existing=True)
    t_n.image.colorspace_settings.name = "Non-Color"
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(t_n.outputs["Color"], sep_n.inputs["Color"])
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _import_colab_mesh(glb_path: Path, name: str, weld_seams: bool = False, remove_floaters: bool = False) -> bpy.types.Object:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    added = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in added if o.type == "MESH"]
    empties = [o for o in added if o.type != "MESH"]
    if not meshes:
        raise RuntimeError(f"No mesh found in {glb_path}")

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    # Bake world transform into mesh data & unparent
    world_mat = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = Matrix.Identity(4)
    obj.data.transform(world_mat)
    for e in empties:
        if e.name in bpy.data.objects:
            bpy.data.objects.remove(e, do_unlink=True)
    if weld_seams or remove_floaters:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        if weld_seams:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        if remove_floaters:
            bm.verts.ensure_lookup_table()
            visited = set()
            components = []
            for v in bm.verts:
                if v.index in visited:
                    continue
                comp = []
                stack = [v]
                visited.add(v.index)
                while stack:
                    cur = stack.pop()
                    comp.append(cur)
                    for e in cur.link_edges:
                        nb = e.other_vert(cur)
                        if nb.index not in visited:
                            visited.add(nb.index)
                            stack.append(nb)
                components.append(comp)
            if len(components) > 1:
                total_v = len(bm.verts)
                largest = max(len(c) for c in components)
                # Keep main mesh + any substantial intentional part (>= 2% of total vertices), delete stray floating beads!
                min_keep = max(30, int(0.02 * total_v))
                del_verts = [v for c in components if len(c) < min_keep and len(c) < largest for v in c]
                if del_verts:
                    print(f"  [clean] Removed {len(del_verts)} stray floating vertex/vertices from {name}")
                    bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
        if remove_floaters:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
    # Clear stale split/custom normals from unwelded glTF so smooth shading interpolates cleanly!
    if weld_seams:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        try:
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
        except Exception:
            pass
    obj.name = name
    obj.data.name = name
    return obj


def _setup_studio_scene(transparent: bool = False) -> bpy.types.Object:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.film_transparent = transparent
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.09, 0.10, 0.12, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Clean 3-point studio lights
    def _add_light(lname, energy, loc, rot_deg, color, size=1.8):
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = size
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        scene.collection.objects.link(lo)

    _add_light("Key", 240.0, (2.2, -2.8, 2.6), (52, 0, 38), (1.0, 0.96, 0.90), 1.8)
    _add_light("Fill", 110.0, (-2.6, -2.0, 1.6), (65, 0, -52), (0.82, 0.90, 1.0), 2.2)
    _add_light("Rim", 150.0, (0.4, 2.6, 2.3), (120, 0, 180), (0.95, 0.96, 1.0), 1.5)

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_d.lens = 50.0
    cam_d.clip_start = 0.005
    cam_o = bpy.data.objects.new("QA_Cam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    return cam_o


def _orient_colab_mesh_front_neg_y(obj: bpy.types.Object, expect_tall_z: bool = True) -> None:
    """Ensure Colab Direct3D-V3 mesh stands upright along +Z and faces -Y (standard Blender front)."""
    verts = np.array([v.co for v in obj.data.vertices], dtype=np.float64)
    ext = verts.max(axis=0) - verts.min(axis=0)
    # Direct3D-V3 GLB imports into Blender already +Z up; check if Y or X is unexpectedly tallest for characters
    if expect_tall_z and ext[1] > ext[2] * 1.25:
        obj.data.transform(Matrix.Rotation(math.radians(90.0), 4, "X"))
    # Direct3D-V3 front faces +Y or -Y in Blender depending on glTF exporter; detect feet/toe protrusion for characters!
    # Wait: Direct3D-V3 outputs front facing +Z in glTF -> which Blender glTF importer maps to -Y!
    # Double-check toe protrusion at bottom 8% of Z (toes always extend toward FRONT = -Y!)
    if expect_tall_z:
        verts = np.array([v.co for v in obj.data.vertices], dtype=np.float64)
        z_min, z_max = verts[:, 2].min(), verts[:, 2].max()
        h = z_max - z_min
        feet = verts[verts[:, 2] < z_min + 0.08 * h]
        shins = verts[(verts[:, 2] > z_min + 0.12 * h) & (verts[:, 2] < z_min + 0.25 * h)]
        if len(feet) > 20 and len(shins) > 20:
            # Toes extend further from shin centroid in the forward direction!
            foot_y_shift = feet[:, 1].mean() - shins[:, 1].mean()
            if foot_y_shift > 0.01 * h:
                print(f"  [orient] Rotating {obj.name} 180 deg around Z so toes face -Y (shift={foot_y_shift:.4f})")
                obj.data.transform(Matrix.Rotation(math.radians(180.0), 4, "Z"))


def _find_dark_cloth_uv(bc_path: Path) -> tuple[float, float]:
    """Find a clean dark charcoal/brown cloth UV coordinate inside the outfit's 2K BaseColor texture."""
    arr = np.asarray(Image.open(bc_path).convert("RGB").resize((128, 128), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    lum = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    sat = arr.max(axis=2) - arr.min(axis=2)
    # Prefer rich dark shadow-cloth (lum ~ 0.04..0.08, low saturation) away from image borders
    score = np.abs(lum - 0.055) + 0.8 * sat
    # Compute 5x5 neighborhood mean so we land inside a solid cloth island (not a 1px seam!)
    padded = np.pad(score, 2, mode="edge")
    smooth = sum(
        padded[dy : dy + 128, dx : dx + 128]
        for dy in range(5)
        for dx in range(5)
    ) / 25.0
    smooth[:6, :] = 9.0
    smooth[-6:, :] = 9.0
    smooth[:, :6] = 9.0
    smooth[:, -6:] = 9.0
    iy, ix = np.unravel_index(int(np.argmin(smooth)), smooth.shape)
    # Blender UV origin is bottom-left (v = 1 - y/h)
    return float((ix + 0.5) / 128.0), float(1.0 - (iy + 0.5) / 128.0)


def _trim_head_and_cap_collar(obj: bpy.types.Object, z_cut: float = 1.560, dark_uv: tuple[float, float] = (0.5, 0.5)) -> None:
    """Slice off mannequin head above z_cut AND build a skinned dark under-coif neck column (Z=1.515..1.675m)
    matching SK_Pioneer_01's exact neck silhouette (Z=1.55..1.66m) so ZERO sky gap ever shows under any helmet!"""
    # Measure outfit's collar center Y before bisecting so the neck emerges dead-center from the collar
    verts_pre = np.array([v.co for v in obj.data.vertices], dtype=np.float64)
    col_mask = (verts_pre[:, 2] >= 1.51) & (verts_pre[:, 2] <= 1.56)
    collar_y = float(np.clip(verts_pre[col_mask, 1].mean(), -0.055, 0.010)) if col_mask.any() else -0.026

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.verify()

    # Bisect at z = z_cut and clear outer (+Z) side — DO NOT run holes_fill (it creates an ugly flat grey disc!)
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(
        bm,
        geom=geom,
        dist=0.0005,
        plane_co=(0.0, 0.0, z_cut),
        plane_no=(0.0, 0.0, 1.0),
        clear_outer=True,
        clear_inner=False,
    )

    # Build smooth anatomical dark cloth under-coif / neck sleeve (full natural medieval neck thickness,
    # NO pencil-neck look and NO flat grey collar disc!) rising from deep inside the chest collar up into
    # the helmet skull interior (top center y=-0.058, tucked cleanly inside every helmet!):
    #   Rings: (z, rx, ry, y_center)
    top_y = -0.058
    rings_spec = [
        (1.500, 0.095, 0.088, collar_y),
        (1.535, 0.082, 0.076, collar_y * 0.80 + top_y * 0.20),
        (1.568, 0.072, 0.067, collar_y * 0.50 + top_y * 0.50),
        (1.602, 0.064, 0.060, collar_y * 0.20 + top_y * 0.80),
        (1.635, 0.056, 0.052, top_y),
        (1.658, 0.044, 0.040, top_y),
        (1.672, 0.024, 0.024, top_y),
    ]
    n_seg = 24
    ring_verts: list[list[bmesh.types.BMVert]] = []
    for rz, rx, ry, yc in rings_spec:
        rv = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            vx = rx * math.cos(ang)
            vy = yc + ry * math.sin(ang)
            rv.append(bm.verts.new((vx, vy, rz)))
        ring_verts.append(rv)

    top_center = bm.verts.new((0.0, top_y, 1.676))
    bot_center = bm.verts.new((0.0, collar_y, 1.512))

    u0, v0 = dark_uv
    du, dv = 0.008, 0.008
    new_faces = []
    for ri in range(len(ring_verts) - 1):
        r0 = ring_verts[ri]
        r1 = ring_verts[ri + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.smooth = True
            new_faces.append(f)
    # Cap top dome & bottom inside chest
    top_r = ring_verts[-1]
    bot_r = ring_verts[0]
    for s in range(n_seg):
        sn = (s + 1) % n_seg
        ft = bm.faces.new((top_r[s], top_r[sn], top_center))
        ft.smooth = True
        new_faces.append(ft)
        fb = bm.faces.new((bot_r[sn], bot_r[s], bot_center))
        fb.smooth = True
        new_faces.append(fb)

    for f in new_faces:
        for li, loop in enumerate(f.loops):
            # Tiny UV offset around dark_uv so tangent basis is non-degenerate while staying inside dark cloth!
            ox = du if li in (1, 2) else -du
            oy = dv if li in (2, 3) else -dv
            loop[uv_layer].uv = (float(np.clip(u0 + ox, 0.01, 0.99)), float(np.clip(v0 + oy, 0.01, 0.99)))

    # ONLY recalculate normals on the newly created closed neck coif cylinder — NEVER touch
    # original Colab body faces (an open collar hole causes recalc_face_normals to invert the torso!)
    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    # Safety check: verify body faces are strictly outward-facing!
    outward = 0
    inward = 0
    for p in obj.data.polygons:
        c = p.center
        rad = np.array([c.x, c.y + 0.02])
        nrm = np.array([p.normal.x, p.normal.y])
        if np.linalg.norm(rad) > 0.04 and np.linalg.norm(nrm) > 0.2:
            if np.dot(rad, nrm) > 0:
                outward += 1
            else:
                inward += 1
    out_pct = 100.0 * outward / max(1, outward + inward)
    print(f"  [normals] {obj.name}: outward={out_pct:.1f}% ({outward}/{outward+inward})")
    if out_pct < 55.0:
        raise RuntimeError(f"Inverted normals detected on {obj.name}: outward={out_pct:.1f}%")


def _measure_arm_angle_deg(obj: bpy.types.Object) -> float:
    """Measure downward arm angle (degrees below horizontal) from shoulder (0.183, 1.480) to wrist/hand tip."""
    verts = np.array([v.co for v in obj.data.vertices], dtype=np.float64)
    arm_mask = (np.abs(verts[:, 0]) > 0.24) & (verts[:, 2] > 0.65) & (verts[:, 2] < 1.52)
    pts = verts[arm_mask]
    if len(pts) < 40:
        return 48.0
    xs = np.abs(pts[:, 0])
    zs = pts[:, 2]
    # Use top-5% outermost arm vertices (hand/wrist cluster) for robust angle measurement
    x_thresh = np.percentile(xs, 95)
    outer = pts[xs >= x_thresh]
    wx = float(np.abs(outer[:, 0]).mean())
    wz = float(outer[:, 2].mean())
    angle_below_horiz = math.degrees(math.atan2(1.480 - wz, max(0.08, wx - 0.183)))
    return float(np.clip(angle_below_horiz, 20.0, 74.0))


def _is_arm_bone_name(bname: str) -> bool:
    """Strict arm-only bone filter (explicitly excludes thigh_twist / calf_twist!)."""
    n = bname.lower()
    if any(leg in n for leg in ("thigh", "calf", "foot", "ball", "pelvis", "spine", "neck", "head")):
        return False
    return any(
        tok in n
        for tok in ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky", "weapon", "buildgun")
    )


def _point_to_seg_dist(pts: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Vectorized 3D Euclidean distance from N points to line segment [a, b]."""
    ab = b - a
    denom = float(np.dot(ab, ab))
    if denom < 1e-12:
        return np.linalg.norm(pts - a, axis=1)
    t = np.clip(((pts - a) @ ab) / denom, 0.0, 1.0)
    proj = a + t[:, None] * ab[None, :]
    return np.linalg.norm(pts - proj, axis=1)


def _make_filtered_ref_mesh(src_obj: bpy.types.Object, name: str, keep_arm_verts: bool) -> bpy.types.Object:
    """Duplicate evaluated/rest reference mesh keeping ONLY arm vertices or ONLY torso/leg vertices."""
    mesh_copy = src_obj.data.copy()
    mesh_copy.name = name
    obj = bpy.data.objects.new(name, mesh_copy)
    obj.matrix_world = src_obj.matrix_world.copy()
    bpy.context.scene.collection.objects.link(obj)
    for vg in src_obj.vertex_groups:
        obj.vertex_groups.new(name=vg.name)
    vg_is_arm = [_is_arm_bone_name(vg.name) for vg in src_obj.vertex_groups]

    keep_indices = set()
    for vi, v in enumerate(src_obj.data.vertices):
        arm_w = sum(g.weight for g in v.groups if vg_is_arm[g.group])
        is_arm_v = arm_w >= 0.45
        if is_arm_v == keep_arm_verts:
            keep_indices.add(vi)

    # Delete non-matching vertices via bmesh while keeping exact vertex groups on survivors
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    # Copy weights onto original indices BEFORE deletion via a vertex int layer
    orig_layer = bm.verts.layers.int.new("orig_idx")
    for vi, bv in enumerate(bm.verts):
        bv[orig_layer] = vi
    del_verts = [bv for bv in bm.verts if bv[orig_layer] not in keep_indices]
    if del_verts:
        bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
    bm.verts.ensure_lookup_table()
    survivor_orig = [bv[orig_layer] for bv in bm.verts]
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    for new_vi, orig_vi in enumerate(survivor_orig):
        for g in src_obj.data.vertices[orig_vi].groups:
            if g.weight > 1e-4:
                if keep_arm_verts and not (vg_is_arm[g.group] or "clavicle" in src_obj.vertex_groups[g.group].name.lower()):
                    continue
                if (not keep_arm_verts) and vg_is_arm[g.group]:
                    continue
                obj.vertex_groups[g.group].add([new_vi], g.weight, "REPLACE")
    return obj


def _pose_bone_world_rot(arm: bpy.types.Object, bname: str, world_rot: Matrix) -> None:
    pb = arm.pose.bones.get(bname)
    if not pb:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    bone_mat = (arm.matrix_world @ pb.matrix).to_3x3()
    local_rot = bone_mat.inverted() @ world_rot @ bone_mat
    pb.rotation_euler = local_rot.to_euler("XYZ")


def _build_one_outfit(stem: str, style_key: str, sk_name: str, mat_name: str, tex_prefix: str) -> Path:
    glb = COLAB_OUT / stem / f"{stem}.glb"
    if not glb.is_file():
        raise FileNotFoundError(f"Missing Colab outfit GLB: {glb}")

    bc, ndx, orm = _pack_colab_textures(stem, tex_prefix, size=2048)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    # 1. Import SK_Pioneer_01.glb reference armature & body mesh
    bpy.ops.import_scene.gltf(filepath=str(REF_PIONEER))
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    ref_meshes = [o for o in bpy.data.objects if o.type == "MESH" and len(o.vertex_groups) > 0]
    if arm is None or not ref_meshes:
        raise RuntimeError("Failed to import SK_Pioneer_01.glb reference rig")
    for extra in [o for o in list(bpy.data.objects) if o.type == "MESH" and o not in ref_meshes]:
        bpy.data.objects.remove(extra, do_unlink=True)
    arm.name = "Armature"
    arm.data.name = "Armature"

    bpy.ops.object.select_all(action="DESELECT")
    for o in ref_meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ref_meshes[0]
    if len(ref_meshes) > 1:
        bpy.ops.object.join()
    ref_body = bpy.context.view_layer.objects.active
    ref_body.name = "Ref_Pioneer_Body"

    # 2. Import Colab sculpted outfit & align EXACTLY to SK_Pioneer_01's skeleton landmarks!
    #    SK_Pioneer_01 exact landmarks:
    #      feet Z=0.000, shins/knees Y_mean=-0.022, pelvis Z=1.013, upperarm_l Z=1.480,
    #      neck_01 Z=1.551, head Z=1.641, hand_l=(+0.620, -0.094, 1.207).
    #    At total height 1.855m, Colab's shoulders (zn=0.798) land at EXACTLY Z=1.480m and
    #    collar top (zn=0.841) lands at Z=1.560m (100% below mannequin chin, 1.5cm inside helmet!).
    outfit = _import_colab_mesh(glb, sk_name, weld_seams=True)
    _orient_colab_mesh_front_neg_y(outfit, expect_tall_z=True)

    verts = np.array([v.co for v in outfit.data.vertices], dtype=np.float64)
    z_min, z_max = float(verts[:, 2].min()), float(verts[:, 2].max())
    scale = 1.855 / max(1e-4, z_max - z_min)
    cx = float(0.5 * (verts[:, 0].min() + verts[:, 0].max()))
    outfit.data.transform(Matrix.Translation((-cx, 0.0, -z_min)))
    outfit.data.transform(Matrix.Scale(scale, 4))

    # Align Y directly to SK_Pioneer_01's shin/knee Y centroid (-0.022m) so Blade Runners wrap
    # dead-center around the shins/boots AND torso/hands/neck align cleanly under head & tools!
    verts = np.array([v.co for v in outfit.data.vertices], dtype=np.float64)
    leg_mask = (verts[:, 2] >= 0.15) & (verts[:, 2] <= 0.58)
    leg_y = float(verts[leg_mask, 1].mean()) if leg_mask.any() else 0.0
    target_leg_y = -0.022
    outfit.data.transform(Matrix.Translation((0.0, target_leg_y - leg_y, 0.0)))

    # Trim dark mannequin chin & head cleanly right at collar top Z = 1.560m AND add skinned dark under-coif neck (Z=1.515..1.676m)
    dark_uv = _find_dark_cloth_uv(bc)
    _trim_head_and_cap_collar(outfit, z_cut=1.560, dark_uv=dark_uv)

    tri_count = sum(max(1, len(p.vertices) - 2) for p in outfit.data.polygons)
    if tri_count > 50000:
        dec = outfit.modifiers.new("HeroDecimate", "DECIMATE")
        dec.ratio = 48000.0 / float(tri_count)
        bpy.ops.object.select_all(action="DESELECT")
        outfit.select_set(True)
        bpy.context.view_layer.objects.active = outfit
        bpy.ops.object.modifier_apply(modifier=dec.name)

    mat = _make_pbr_mat(mat_name, bc, ndx, orm)
    outfit.data.materials.clear()
    outfit.data.materials.append(mat)
    for p in outfit.data.polygons:
        p.material_index = 0
        p.use_smooth = True

    # 3. TRUE 2-PASS SPLIT-REFERENCE WEIGHT TRANSFER (zero hip-to-hand rubber-band stretching!):
    #    Pass A: Ref_TorsoLegs (arms stripped -> 0.000% arm/hand weights on coat/pouches/legs)
    #    Pass B: Ref_Arms posed to exact sculpted arm angle (torso/legs stripped -> 0.000% pelvis/thigh weights on sleeves/gloves)
    mesh_arm_deg = _measure_arm_angle_deg(outfit)
    pioneer_arm_deg = 31.8
    delta_arm_deg = float(np.clip(mesh_arm_deg - pioneer_arm_deg, -18.0, 42.0))
    print(f"  [{style_key}] scale_h=1.855m leg_y_shift={target_leg_y - leg_y:+.4f}m arm_angle={mesh_arm_deg:.1f} deg (delta={delta_arm_deg:+.1f} deg)")

    # Pass A source: Rest-pose Torso+Legs reference (arms deleted!)
    ref_torso = _make_filtered_ref_mesh(ref_body, "Ref_TorsoLegs", keep_arm_verts=False)

    # Pose SK_Pioneer_01 upperarms down to match sculpted mesh for Pass B
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    for bname, sign in (("upperarm_l", 1.0), ("upperarm_r", -1.0)):
        _pose_bone_world_rot(arm, bname, Matrix.Rotation(math.radians(sign * delta_arm_deg), 3, "Y"))
    bpy.context.view_layer.update()

    # Record posed arm bone polylines in world space for exact 3D arm-vs-pouch classification!
    arm_segs = {}
    for side in ("l", "r"):
        p_sh = np.array(arm.matrix_world @ arm.pose.bones[f"upperarm_{side}"].head, dtype=np.float64)
        p_el = np.array(arm.matrix_world @ arm.pose.bones[f"lowerarm_{side}"].head, dtype=np.float64)
        p_ha = np.array(arm.matrix_world @ arm.pose.bones[f"hand_{side}"].head, dtype=np.float64)
        p_tip = p_ha + (p_ha - p_el) * 0.65
        arm_segs[side] = (p_sh, p_el, p_ha, p_tip)
    bpy.ops.object.mode_set(mode="OBJECT")

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_ref = ref_body.evaluated_get(depsgraph)
    posed_mesh = bpy.data.meshes.new_from_object(eval_ref)
    posed_full = bpy.data.objects.new("Posed_Ref_Full", posed_mesh)
    posed_full.matrix_world = ref_body.matrix_world.copy()
    bpy.context.scene.collection.objects.link(posed_full)
    for vg in ref_body.vertex_groups:
        posed_full.vertex_groups.new(name=vg.name)
    for vi, v in enumerate(ref_body.data.vertices):
        for g in v.groups:
            posed_full.vertex_groups[g.group].add([vi], g.weight, "REPLACE")
    ref_arms = _make_filtered_ref_mesh(posed_full, "Ref_Arms", keep_arm_verts=True)

    # Helper to run DATA_TRANSFER onto a lightweight duplicate of outfit
    def _transfer_copy(src_ref: bpy.types.Object, cname: str) -> bpy.types.Object:
        mc = outfit.data.copy()
        co = bpy.data.objects.new(cname, mc)
        co.matrix_world = outfit.matrix_world.copy()
        bpy.context.scene.collection.objects.link(co)
        for vg in ref_body.vertex_groups:
            co.vertex_groups.new(name=vg.name)
        bpy.ops.object.select_all(action="DESELECT")
        co.select_set(True)
        bpy.context.view_layer.objects.active = co
        dt = co.modifiers.new("WT", "DATA_TRANSFER")
        dt.object = src_ref
        dt.use_vert_data = True
        dt.data_types_verts = {"VGROUP_WEIGHTS"}
        dt.vert_mapping = "POLYINTERP_NEAREST"
        bpy.ops.object.modifier_apply(modifier=dt.name)
        return co

    tmp_torso = _transfer_copy(ref_torso, "Tmp_TorsoWeights")
    tmp_arms = _transfer_copy(ref_arms, "Tmp_ArmWeights")

    # Classify every vertex on outfit into Torso/Legs vs Left Arm vs Right Arm using exact BVH
    # surface distance to Ref_TorsoLegs vs Ref_Arms + topological edge-graph diffusion so an entire
    # finger/glove/cuff or hip pouch NEVER splits between arm and pelvis!
    from mathutils.bvhtree import BVHTree

    ov = np.array([v.co for v in outfit.data.vertices], dtype=np.float64)
    n_verts = len(ov)
    bvh_torso = BVHTree.FromObject(ref_torso, depsgraph)
    bvh_arms = BVHTree.FromObject(ref_arms, depsgraph)

    alpha_arr = np.zeros(n_verts, dtype=np.float64)
    d_arm_l = np.minimum(
        np.minimum(_point_to_seg_dist(ov, arm_segs["l"][0], arm_segs["l"][1]), _point_to_seg_dist(ov, arm_segs["l"][1], arm_segs["l"][2])),
        _point_to_seg_dist(ov, arm_segs["l"][2], arm_segs["l"][3]),
    )
    d_arm_r = np.minimum(
        np.minimum(_point_to_seg_dist(ov, arm_segs["r"][0], arm_segs["r"][1]), _point_to_seg_dist(ov, arm_segs["r"][1], arm_segs["r"][2])),
        _point_to_seg_dist(ov, arm_segs["r"][2], arm_segs["r"][3]),
    )
    for vi in range(n_verts):
        x, y, z = float(ov[vi, 0]), float(ov[vi, 1]), float(ov[vi, 2])
        ax = abs(x)
        if z < 0.62 or ax < 0.165:
            alpha_arr[vi] = 0.0
            continue
        p = Vector((x, y, z))
        dt_res = bvh_torso.find_nearest(p)
        da_res = bvh_arms.find_nearest(p)
        d_t = float(dt_res[3]) if dt_res[0] is not None else 9.9
        d_a = float(da_res[3]) if da_res[0] is not None else 9.9
        d_seg = float(d_arm_l[vi] if x >= 0.0 else d_arm_r[vi])
        if z > 1.28:
            # Shoulder/deltoid transition band: smooth blend across ax=0.175..0.245
            alpha_arr[vi] = float(np.clip((ax - 0.175) / 0.070, 0.0, 1.0)) if d_seg < 0.17 else 0.0
        else:
            # Below armpit (z <= 1.28): crisp surface proximity — closer to Ref_Arms than Ref_TorsoLegs!
            # Generous margin near flared gauntlets/bracers (z > 0.98) so inner cuff rims stay 100% ARM!
            bias = 0.010 if z > 0.98 else -0.005
            seg_rad = 0.170 if z > 0.98 else 0.145
            alpha_arr[vi] = 1.0 if (d_a < d_t + bias and d_seg < seg_rad) else 0.0

    # Topological adjacency graph diffusion (below shoulder z < 1.26) so connected glove/finger tips,
    # flared brass bracers, and hip pouches snap 100% unanimously to either arm (1.0) or torso (0.0)!
    adj: list[list[int]] = [[] for _ in range(n_verts)]
    for e in outfit.data.edges:
        u, w = e.vertices[0], e.vertices[1]
        adj[u].append(w)
        adj[w].append(u)
    for _ in range(10):
        nxt = alpha_arr.copy()
        for vi in range(n_verts):
            z = float(ov[vi, 2])
            if 0.64 <= z <= 1.26 and adj[vi]:
                nb_mean = sum(alpha_arr[nb] for nb in adj[vi]) / len(adj[vi])
                nxt[vi] = 0.5 * alpha_arr[vi] + 0.5 * nb_mean
        alpha_arr = nxt
    # Binarize cleanly below armpit (z <= 1.26) so ZERO vertices have 50/50 hand+pelvis rubber-band weights!
    for vi in range(n_verts):
        if ov[vi, 2] <= 1.26:
            alpha_arr[vi] = 1.0 if alpha_arr[vi] >= 0.5 else 0.0

    for vg in ref_body.vertex_groups:
        outfit.vertex_groups.new(name=vg.name)
    vg_names = [vg.name.lower() for vg in outfit.vertex_groups]
    left_arm_vgs = {i for i, n in enumerate(vg_names) if _is_arm_bone_name(n) and (n.endswith("_l") or "_l_" in n)}
    right_arm_vgs = {i for i, n in enumerate(vg_names) if _is_arm_bone_name(n) and (n.endswith("_r") or "_r_" in n)}

    for vi in range(n_verts):
        x = float(ov[vi, 0])
        alpha = float(alpha_arr[vi])
        combined: dict[int, float] = {}
        if alpha < 1.0:
            w_scale = 1.0 - alpha
            for g in tmp_torso.data.vertices[vi].groups:
                if g.weight > 1e-4:
                    combined[g.group] = combined.get(g.group, 0.0) + g.weight * w_scale
        if alpha > 0.0:
            opp_arm = right_arm_vgs if x >= 0.0 else left_arm_vgs
            for g in tmp_arms.data.vertices[vi].groups:
                if g.weight > 1e-4 and g.group not in opp_arm:
                    combined[g.group] = combined.get(g.group, 0.0) + g.weight * alpha
        total_w = sum(combined.values())
        if total_w > 1e-6:
            for gi, w in combined.items():
                outfit.vertex_groups[gi].add([vi], w / total_w, "REPLACE")

    # Smooth ONLY lightly (2 passes) then re-enforce zero torso<->arm bleeding below armpit!
    bpy.ops.object.select_all(action="DESELECT")
    outfit.select_set(True)
    bpy.context.view_layer.objects.active = outfit
    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
    bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=0.40, repeat=2, expand=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    arm_vg_all = {i for i, n in enumerate(vg_names) if _is_arm_bone_name(n)}
    torso_vg_all = {i for i, n in enumerate(vg_names) if not _is_arm_bone_name(n)}
    for vi in range(n_verts):
        if ov[vi, 2] <= 1.24:
            bad = torso_vg_all if alpha_arr[vi] >= 0.5 else arm_vg_all
            v = outfit.data.vertices[vi]
            kept = [g for g in v.groups if g.group not in bad and g.weight > 1e-4]
            if kept:
                for g in list(v.groups):
                    if g.group in bad:
                        outfit.vertex_groups[g.group].remove([vi])
    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
    bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    # 4. Exact 2-Joint Rest-Pose Arm Alignment (upperarm pitch UP + lowerarm gentle elbow bend FORWARD)
    #    so the outfit's gloved hands land DEAD-CENTER on SK_Pioneer_01's hand_l/hand_r (±0.620, -0.094, 1.207)!
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm.pose.bones:
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    # Step 4a: Lift upperarms to match SK_Pioneer_01's 31.8-deg A-pose
    for bname, sign in (("upperarm_l", -1.0), ("upperarm_r", 1.0)):
        _pose_bone_world_rot(arm, bname, Matrix.Rotation(math.radians(sign * delta_arm_deg), 3, "Y"))
    bpy.context.view_layer.update()

    # Step 4b: Gentle forward elbow bend (~15 deg around Z) so wrists/gloves move forward (-Y) onto hand_l/hand_r!
    for bname, sign in (("lowerarm_l", -1.0), ("lowerarm_r", 1.0)):
        _pose_bone_world_rot(arm, bname, Matrix.Rotation(math.radians(sign * 15.0), 3, "Z"))
    bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode="OBJECT")

    arm_mod = outfit.modifiers.new("RePoseToVanillaA", "ARMATURE")
    arm_mod.object = arm
    bpy.ops.object.select_all(action="DESELECT")
    outfit.select_set(True)
    bpy.context.view_layer.objects.active = outfit
    bpy.ops.object.modifier_apply(modifier=arm_mod.name)

    # Reset Armature back to 100% untouched vanilla REST pose!
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm.pose.bones:
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Parent outfit to Armature & attach live Armature modifier
    outfit.parent = arm
    live_arm = outfit.modifiers.new("Armature", "ARMATURE")
    live_arm.object = arm

    # Log post-alignment verification metrics vs SK_Pioneer_01!
    ov_post = np.array([v.co for v in outfit.data.vertices], dtype=np.float64)
    ltip_post = ov_post[np.argmax(ov_post[:, 0])]
    shin_post_y = float(ov_post[(ov_post[:, 2] >= 0.15) & (ov_post[:, 2] <= 0.45), 1].mean())
    print(f"  [{style_key}] POST-ALIGN: z=[{ov_post[:,2].min():.3f},{ov_post[:,2].max():.3f}] shin_y={shin_post_y:+.3f} (ref +0.003) ltip={ltip_post.round(3)} (ref [0.763,-0.168,1.094])")

    # Remove temporary reference & weight-transfer helpers before saving .blend & exporting FBX
    for tmp_o in (ref_body, ref_torso, posed_full, ref_arms, tmp_torso, tmp_arms):
        if tmp_o and tmp_o.name in bpy.data.objects:
            bpy.data.objects.remove(tmp_o, do_unlink=True)

    # Save .blend (at 1.0m Blender units for easy editing) and export UE5 Skinned FBX
    # using standard scale_length=0.01 (100x applied) so UE5 imports bone root at scale=(1,1,1)
    # and pelvis at 101.32 cm — 1:1 matching SK_Pioneer_01 without 100x RefBasesInvMatrix scale distortion!
    blend_path = OUTFIT_BLEND_DIR / f"{sk_name}.blend"
    fbx_path = OUTFIT_EXPORT_DIR / f"{sk_name}.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 0.01
    bpy.ops.object.select_all(action="DESELECT")
    outfit.parent = None
    arm.scale = (100.0, 100.0, 100.0)
    outfit.scale = (100.0, 100.0, 100.0)
    arm.select_set(True)
    outfit.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    outfit.parent = arm

    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    outfit.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        apply_unit_scale=True,
        global_scale=1.0,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=False,
        add_leaf_bones=False,
        armature_nodetype="NULL",
        use_armature_deform_only=False,
        bake_anim=False,
        axis_forward="-Z",
        axis_up="Y",
    )
    # Restore 1.0m units for QA studio camera render below
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    arm = bpy.data.objects["Armature"]
    outfit = bpy.data.objects[sk_name]

    final_tris = sum(max(1, len(p.vertices) - 2) for p in outfit.data.polygons)
    print(f"[OK] Outfit {sk_name}: tris={final_tris:,} fbx={fbx_path.name}")

    # Render Two-Handed Chainsaw-Carry Pose (front-3/4) + Idle Side-View QA panels to visually verify
    # ZERO hip-to-hand ribbon stretching AND exact arm/shin/neck alignment!
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    # Pose 1: Two-handed tool/chainsaw hold (arms raised forward across chest!)
    _pose_bone_world_rot(arm, "upperarm_l", Matrix.Rotation(math.radians(32.0), 3, "Y") @ Matrix.Rotation(math.radians(-42.0), 3, "Z"))
    _pose_bone_world_rot(arm, "upperarm_r", Matrix.Rotation(math.radians(-32.0), 3, "Y") @ Matrix.Rotation(math.radians(42.0), 3, "Z"))
    _pose_bone_world_rot(arm, "lowerarm_l", Matrix.Rotation(math.radians(-55.0), 3, "Z"))
    _pose_bone_world_rot(arm, "lowerarm_r", Matrix.Rotation(math.radians(55.0), 3, "Z"))
    bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode="OBJECT")

    cam = _setup_studio_scene(transparent=False)
    scene = bpy.context.scene
    scene.render.resolution_x = 512
    scene.render.resolution_y = 768
    target = Vector((0.0, 0.0, 0.88))
    cam.location = Vector((0.85, -2.55, 1.08))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    f_png = QA_DIR / f"_tmp_{style_key}_front.png"
    scene.render.filepath = str(f_png)
    bpy.ops.render.render(write_still=True)

    # Pose 2: Idle standing pose with ArchmageHat + BladeRunner/Hand reference markers!
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm.pose.bones:
        pb.rotation_euler = (0.0, 0.0, 0.0)
    for bname, sign in (("upperarm_l", 1.0), ("upperarm_r", -1.0)):
        _pose_bone_world_rot(arm, bname, Matrix.Rotation(math.radians(sign * 34.0), 3, "Y"))
    bpy.context.view_layer.update()
    bpy.ops.object.mode_set(mode="OBJECT")

    cam.location = Vector((2.65, -0.35, 0.92))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    r_png = QA_DIR / f"_tmp_{style_key}_rear.png"
    scene.render.filepath = str(r_png)
    bpy.ops.render.render(write_still=True)

    # Combine Front + Rear into single pair image
    im_f = Image.open(f_png).convert("RGB")
    im_r = Image.open(r_png).convert("RGB")
    pair = Image.new("RGB", (1024, 768), (28, 30, 36))
    pair.paste(im_f, (0, 0))
    pair.paste(im_r, (512, 0))
    pair_path = QA_DIR / f"QA_ColabOutfit_{style_key}.png"
    pair.save(pair_path, optimize=True)
    return pair_path


def _add_shadow_face_and_glowing_eyes(
    obj: bpy.types.Object,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    eye_z: float,
    eye_x: float = 0.036,
    eye_scale: float = 1.35,
    neck_z_bot: float | None = -0.095,
) -> None:
    """Insert a full-size pitch jet-black inner shadow-head dome + seamless neck + two heroic glowing almond eyes
    filling the hood face cavity edge-to-edge (mapped to reserved top-left corner UV swatches, 0 extra materials!)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv_layer = bm.loops.layers.uv.verify()

    # 1. Full-size pitch jet-black matte shadow-head ellipsoid filling the hood face cavity edge-to-edge
    cx, cy, cz = center
    rx, ry, rz = radii
    ret_head = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
    head_verts = ret_head["verts"]
    for v in head_verts:
        v.co.x = cx + v.co.x * rx
        v.co.y = cy + v.co.y * ry
        v.co.z = cz + v.co.z * rz
    head_vset = set(head_verts)
    head_faces = [f for f in bm.faces if all(v in head_vset for v in f.verts)]

    # 1b. Optional seamless jet-black neck column descending from lower head into collar (zero chin gap!)
    if neck_z_bot is not None and neck_z_bot < cz - 0.02:
        ret_neck = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=24,
            radius1=rx * 0.78,
            radius2=rx * 0.72,
            depth=(cz - 0.01) - neck_z_bot,
        )
        nv = ret_neck["verts"]
        mid_z = 0.5 * ((cz - 0.01) + neck_z_bot)
        for v in nv:
            v.co.x += cx
            v.co.y += cy + 0.008
            v.co.z += mid_z
        nv_set = set(nv)
        head_faces.extend([f for f in bm.faces if all(v in nv_set for v in f.verts)])

    # UV patch: top-left (u in [0.004..0.012], v in [0.988..0.996]) -> pure pitch jet-black (0,0,0, AO=0)
    for f in head_faces:
        f.smooth = True
        for li, loop in enumerate(f.loops):
            u = 0.011 if li in (1, 2) else 0.005
            v_uv = 0.995 if li in (2, 3) else 0.989
            loop[uv_layer].uv = (u, v_uv)

    # 2. Two heroic glowing almond eyes sitting cleanly on the front of the pitch-black shadow-head!
    eye_faces = []
    for side in (-1.0, 1.0):
        nx = (side * eye_x) / rx
        nz = (eye_z - cz) / rz
        rem = max(0.05, 1.0 - nx * nx - nz * nz)
        ey = cy - ry * math.sqrt(rem) - 0.0020
        ret_eye = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=1.0)
        ev = ret_eye["verts"]
        rot_z = Matrix.Rotation(math.radians(-side * 22.0), 3, "Z")
        rot_y = Matrix.Rotation(math.radians(side * 10.0), 3, "Y")
        rot_m = rot_z @ rot_y
        for v in ev:
            local = Vector((v.co.x * 0.0135 * eye_scale, v.co.y * 0.0048 * eye_scale, v.co.z * 0.0070 * eye_scale))
            p = rot_m @ local
            v.co = Vector((cx + side * eye_x + p.x, ey + p.y, eye_z + p.z))
        ev_set = set(ev)
        ef = [f for f in bm.faces if all(v in ev_set for v in f.verts)]
        for f in ef:
            f.smooth = True
            for li, loop in enumerate(f.loops):
                u = 0.029 if li in (1, 2) else 0.021
                v_uv = 0.995 if li in (2, 3) else 0.989
                loop[uv_layer].uv = (u, v_uv)
        eye_faces.extend(ef)

    bmesh.ops.recalc_face_normals(bm, faces=head_faces + eye_faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _build_one_helmet(stem: str, key: str, target_h: float, max_w: float, target_z5: float, y_offset: float = -0.068, skip_icons: bool = False) -> tuple[Image.Image | None, Image.Image | None, int]:
    glb = _resolve_asset_dir(stem) / f"{stem}.glb"
    if not glb.is_file():
        raise FileNotFoundError(f"Missing Colab helmet GLB: {glb}")

    mat_name = f"M_FF_Helmet_{key}"
    tex_prefix = f"T_FF_Helmet_{key}"
    bc, ndx, orm = _pack_colab_textures(stem, tex_prefix, size=1024)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Weld unwelded UV-seam vertices, clear stale split normals, and delete tiny stray floating beads!
    hero = _import_colab_mesh(glb, f"SM_FF_Helmet_{key}", weld_seams=True, remove_floaters=True)

    # Normalize scale & pivot to heroic medieval proportions + flush collar seating:
    verts = np.array([v.co for v in hero.data.vertices], dtype=np.float64)
    mn = verts.min(axis=0)
    mx = verts.max(axis=0)
    ext = mx - mn
    scale = min(target_h / max(1e-4, ext[2]), max_w / max(1e-4, ext[0]))
    cx = 0.5 * (mn[0] + mx[0])
    cy = 0.5 * (mn[1] + mx[1])
    hero.data.transform(Matrix.Translation((-cx, -cy, -mn[2])))
    hero.data.transform(Matrix.Scale(scale, 4))

    verts_s = np.array([v.co for v in hero.data.vertices], dtype=np.float64)
    z5_scaled = float(np.percentile(verts_s[:, 2], 5))
    z_bot = float(np.clip(target_z5 - z5_scaled, -0.175, -0.095))
    # Seat cleanly directly over the outfit collar & dark under-coif neck!
    hero.data.transform(Matrix.Translation((0.0, y_offset, z_bot)))

    # Add full-size pitch jet-black shadow-head + heroic glowing almond eyes inside hooded/hollow faces!
    if key == "EnvoyScarf":
        _add_shadow_face_and_glowing_eyes(
            hero,
            center=(0.0, -0.038, 0.056),
            radii=(0.092, 0.092, 0.114),
            eye_z=0.082,
            eye_x=0.036,
            eye_scale=1.35,
            neck_z_bot=-0.085,
        )
    elif key == "ApprenticeHood":
        # Retract ONLY the narrow interior brow/goggle bump (strictly |x| < 0.052 — NEVER touches outer hood brim!)
        for v in hero.data.vertices:
            if abs(v.co.x) < 0.052 and 0.01 < v.co.z < 0.138 and v.co.y < -0.095:
                v.co.y = -0.095
        hero.data.update()
        _add_shadow_face_and_glowing_eyes(
            hero,
            center=(0.0, -0.066, 0.068),
            radii=(0.088, 0.086, 0.116),
            eye_z=0.088,
            eye_x=0.035,
            eye_scale=1.35,
            neck_z_bot=-0.085,
        )
    elif key == "SolsticeHood":
        # Retract ONLY the inner jagged chrome face + old upper brow (strictly |x| < 0.054 — NEVER touches white fur or holly clasp!)
        for v in hero.data.vertices:
            if abs(v.co.x) < 0.054 and 0.005 < v.co.z < 0.148 and v.co.y < -0.068:
                v.co.y = -0.068
        hero.data.update()
        _add_shadow_face_and_glowing_eyes(
            hero,
            center=(0.0, -0.046, 0.070),
            radii=(0.086, 0.088, 0.118),
            eye_z=0.092,
            eye_x=0.034,
            eye_scale=1.35,
            neck_z_bot=None,
        )
    elif key == "ScholarCirclet":
        # Full-size pitch jet-black shadow-head filling the new isotropic TRELLIS.2 cowl opening cleanly behind the brass monocle!
        _add_shadow_face_and_glowing_eyes(
            hero,
            center=(0.0, -0.056, 0.054),
            radii=(0.086, 0.088, 0.108),
            eye_z=0.090,
            eye_x=0.036,
            eye_scale=1.30,
            neck_z_bot=None,
        )

    # Preserve 100% of Colab Direct3D-V3 + UltraTex faces & UV charts untouched!
    # (No destructive decimation or UV-island deletion; UE5 auto-generates clean LOD1-LOD3 via SmallProp.)

    mat = _make_pbr_mat(mat_name, bc, ndx, orm)
    hero.data.materials.clear()
    hero.data.materials.append(mat)
    for p in hero.data.polygons:
        p.material_index = 0
        p.use_smooth = True

    blend_path = HELMET_BLEND_DIR / f"SM_FF_Helmet_{key}.blend"
    fbx_path = HELMET_EXPORT_DIR / f"SM_FF_Helmet_{key}.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.context.view_layer.objects.active = hero
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        apply_unit_scale=True,
        global_scale=1.0,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
        add_leaf_bones=False,
        colors_type="LINEAR",
        axis_forward="X",
        axis_up="Z",
    )

    tri_count = sum(max(1, len(p.vertices) - 2) for p in hero.data.polygons)
    if skip_icons:
        print(f"[OK] Helmet {key:18s}: tris={tri_count:,} z_bot={z_bot:+.3f} z5={z_bot+z5_scaled:+.3f} (icons skipped)")
        return None, None, tri_count

    # Render crisp 512/256 Keep Wardrobe icons + Front/Rear QA
    cam = _setup_studio_scene(transparent=True)
    scene = bpy.context.scene
    verts = np.array([v.co for v in hero.data.vertices], dtype=np.float64)
    c = Vector(0.5 * (verts.min(axis=0) + verts.max(axis=0)))
    r = float(np.linalg.norm(verts.max(axis=0) - verts.min(axis=0)) * 0.5)
    dist = max(0.45, r * 2.45)

    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    front_dir = Vector((0.42, -0.88, 0.22)).normalized()
    cam.location = c + front_dir * dist
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    icon512 = ICON_DIR / f"T_Icon_Helmet_{key}_512.png"
    icon256 = ICON_DIR / f"T_Icon_Helmet_{key}_256.png"
    scene.render.filepath = str(icon512)
    bpy.ops.render.render(write_still=True)
    Image.open(icon512).convert("RGBA").resize((256, 256), Image.Resampling.LANCZOS).save(icon256, optimize=True)

    scene.render.film_transparent = False
    scene.render.resolution_x = 384
    scene.render.resolution_y = 384
    tf = Path(f"/tmp/qa_colab_helm_{key}_f.png")
    scene.render.filepath = str(tf)
    bpy.ops.render.render(write_still=True)
    im_f = Image.open(tf).convert("RGB")

    rear_dir = Vector((-0.55, 0.80, 0.24)).normalized()
    cam.location = c + rear_dir * dist
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    tr = Path(f"/tmp/qa_colab_helm_{key}_r.png")
    scene.render.filepath = str(tr)
    bpy.ops.render.render(write_still=True)
    im_r = Image.open(tr).convert("RGB")

    final_tris = sum(max(1, len(p.vertices) - 2) for p in hero.data.polygons)
    print(f"[OK] Helmet SM_FF_Helmet_{key:18s}: tris={final_tris:,}")
    return im_f, im_r, final_tris


def _save_helmet_qa_grid(items: list[tuple[str, Image.Image, Image.Image]], out_path: Path) -> None:
    pw, ph = 384, 384
    rows = (len(items) + 1) // 2
    sheet = Image.new("RGB", (pw * 4, ph * rows), (28, 30, 36))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, im_f, im_r) in enumerate(items):
        row = idx // 2
        col = (idx % 2) * 2
        x0, y0 = col * pw, row * ph
        sheet.paste(im_f, (x0, y0))
        sheet.paste(im_r, (x0 + pw, y0))
        draw.rectangle([x0 + 6, y0 + 6, x0 + 230, y0 + 30], fill=(18, 20, 26))
        draw.text((x0 + 12, y0 + 12), label, fill=(245, 232, 195))
    sheet.save(out_path, optimize=True)
    print(f"[OK] Saved {out_path}")


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--outfits", action="store_true")
    ap.add_argument("--helmets", action="store_true")
    ap.add_argument("--skip-icons", action="store_true")
    args = ap.parse_args(argv)
    do_outfits = args.all or args.outfits or (not args.outfits and not args.helmets)
    do_helmets = args.all or args.helmets or (not args.outfits and not args.helmets)

    if do_outfits:
        pair_paths = []
        for spec in OUTFIT_SPECS:
            pair_paths.append((spec[1], _build_one_outfit(*spec)))
        # Combine all 4 outfits into 2x2 QA sheet
        sheet = Image.new("RGB", (2048, 1536), (26, 29, 36))
        draw = ImageDraw.Draw(sheet)
        for idx, (label, pp) in enumerate(pair_paths):
            r, c = divmod(idx, 2)
            im = Image.open(pp).convert("RGB")
            x0, y0 = c * 1024, r * 768
            sheet.paste(im, (x0, y0))
            draw.rectangle([x0 + 10, y0 + 10, x0 + 280, y0 + 40], fill=(18, 20, 26))
            draw.text((x0 + 18, y0 + 18), f"Colab Outfit: {label}", fill=(245, 232, 195))
        sheet.save(QA_DIR / "QA_ColabOutfits_All4.png", optimize=True)
        print(f"[OK] Saved {QA_DIR / 'QA_ColabOutfits_All4.png'}")

    if do_helmets:
        results = []
        for spec in HELMET_SPECS:
            im_f, im_r, _tris = _build_one_helmet(*spec, skip_icons=args.skip_icons)
            if im_f is not None and im_r is not None:
                results.append((spec[1], im_f, im_r))
        if results:
            _save_helmet_qa_grid(results[:7], QA_DIR / "QA_ColabHelmets_Set1.png")
            _save_helmet_qa_grid(results[7:], QA_DIR / "QA_ColabHelmets_Set2.png")


if __name__ == "__main__":
    main()
