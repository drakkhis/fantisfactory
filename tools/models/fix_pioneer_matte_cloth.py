#!/usr/bin/env python3
"""
Eliminate glossy/wet-plastic reflections on Pioneer 3D Fantasy Outfits & Helmets
(`MI_FF_Outfit_*` and `MI_FF_Helmet_*`) by:
  1. Backing up original `assets/textures/pioneer_colab/*_MREA.png` once to
     `assets/textures/backup_pre_matte_pioneer/`.
  2. Clamping cloth/fabric/leather regions (`IDMask.R > 0.05` or `IDMask.G > 0.05`
     or non-metallic areas) to `Metallic (R) = 0.0` and matte `Roughness (G) = 0.84..0.96`.
  3. Keeping genuine metal armor/gold trim (`Metallic >= 0.55` outside cloth IDMask)
     at realistic satin forged metal roughness (`0.42..0.64`) and `Metallic <= 0.82`
     so robes, cloaks, and hats never look shiny/reflective in sunlight.
  4. Lowering `Fuzz Strenght` (0.04) and raising `Cloth Roughness Multiplier` (1.20)
     in `ue_import_manifest_pioneer_outfits_mi.json` & `ue_import_manifest_pioneer_helmets_mi.json`.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
COLAB_DIR = REPO_ROOT / "assets" / "textures" / "pioneer_colab"
BACKUP_DIR = REPO_ROOT / "assets" / "textures" / "backup_pre_matte_pioneer"


def process_mrea_textures() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    mrea_files = sorted(COLAB_DIR.glob("*_MREA.png"))
    for p in mrea_files:
        bkp = BACKUP_DIR / p.name
        if not bkp.is_file():
            shutil.copy2(p, bkp)

        # Always process idempotently from the clean backup!
        mrea = np.asarray(Image.open(bkp).convert("RGBA"), dtype=np.float32) / 255.0
        id_path = p.with_name(p.name.replace("_MREA.png", "_IDMask.png"))
        if id_path.is_file():
            idm = np.asarray(Image.open(id_path).convert("RGBA"), dtype=np.float32) / 255.0
            if idm.shape[:2] != mrea.shape[:2]:
                idm = np.asarray(
                    Image.open(id_path).convert("RGBA").resize((mrea.shape[1], mrea.shape[0]), Image.Resampling.BILINEAR),
                    dtype=np.float32,
                ) / 255.0
            cloth_mask = np.clip(np.maximum(idm[..., 0], idm[..., 1]) * 3.0, 0.0, 1.0)
        else:
            cloth_mask = np.zeros(mrea.shape[:2], dtype=np.float32)

        metal_in = mrea[..., 0]
        rough_in = mrea[..., 1]
        emis_in = mrea[..., 2]
        ao_in = mrea[..., 3]

        is_heavy_metal_asset = any(
            k in p.name for k in ("Knight", "Crown", "Greathelm", "FoundryVisor", "FounderCrest", "DragonHornHelm")
        )
        metal_thresh = 0.45 if is_heavy_metal_asset else 0.62

        # True metal mask: high raw metallic AND not marked as cloth in IDMask
        true_metal = np.clip((metal_in - metal_thresh) / 0.18, 0.0, 1.0) * (1.0 - cloth_mask)

        # Cloth / leather / robe pixels: ZERO metallic, strictly matte roughness 0.84..0.96
        matte_rough = np.clip(0.84 + (rough_in - 0.35) * 0.22, 0.82, 0.96)
        # Metal trim / armor pixels: satin forged metal roughness 0.44..0.64, metallic capped at 0.82
        metal_rough = np.clip(0.44 + (rough_in - 0.25) * 0.35, 0.42, 0.66)
        metal_out = np.clip(metal_in * 0.82, 0.0, 0.82) * true_metal

        rough_out = matte_rough * (1.0 - true_metal) + metal_rough * true_metal

        out = np.stack([metal_out, rough_out, emis_in, ao_in], axis=-1)
        out_u8 = np.clip(out * 255.0, 0.0, 255.0).round().astype(np.uint8)
        Image.fromarray(out_u8, "RGBA").save(p, optimize=True)
        print(
            f"[MATTE] {p.name:42s} | M: {metal_in.mean():.2f}->{metal_out.mean():.2f} | "
            f"R: {rough_in.mean():.2f}->{rough_out.mean():.2f}"
        )


def update_pioneer_manifests() -> None:
    metal_names = ("Knight", "Crown", "Greathelm", "FoundryVisor", "FounderCrest", "DragonHornHelm")
    for rel in (
        "assets/packs/manifests/ue_import_manifest_pioneer_outfits_mi.json",
        "assets/packs/manifests/ue_import_manifest_pioneer_helmets_mi.json",
    ):
        mp = REPO_ROOT / rel
        data = json.loads(mp.read_text(encoding="utf-8"))
        for mi in data.get("material_instances", []):
            name = mi.get("name", "")
            is_metal = any(k in name for k in metal_names)
            is_artificer = "Artificer" in name
            sc = mi.setdefault("scalars", {})
            # Kill MM_Cloth_Master's vanilla 0.248 high-vis reflector strip shine & grazing Fresnel glare
            # WITHOUT overriding `Min` (0.025) or `Max` (0.90), which clamp the player's custom outfit colors!
            sc.pop("Min", None)
            sc.pop("Max", None)
            sc.pop("Roughness", None)
            sc["Fuzz Strenght"] = 0.0
            sc["Fresnel Exponent"] = 10.0
            sc["Reflector Roughness"] = 0.96
            sc["Cloth Roughness Multiplier"] = 1.25
            sc["RougnessMultiply"] = 1.25
            if is_metal:
                sc["Metallic"] = 0.45
            elif is_artificer:
                sc["Metallic"] = 0.15
            else:
                sc["Metallic"] = 0.0
        mp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"[MANIFEST] Updated strict matte MM_Cloth_Master scalars in {rel}")


def zero_retroreflector_alpha_on_idmasks() -> None:
    """Zero IDMask.Alpha (MM_Cloth_Master's high-vis retro-reflector tape channel) across all Pioneer IDMasks."""
    patterns = (
        "assets/textures/pioneer_colab/*_IDMask.png",
        "assets/textures/ue_ready/pioneer/gloves_1p/*_IDMask.png",
        "assets/textures/ue_ready/pioneer/*_IDMask.png",
    )
    count = 0
    for pat in patterns:
        for p in sorted(REPO_ROOT.glob(pat)):
            arr = np.asarray(Image.open(p).convert("RGBA"), dtype=np.uint8)
            if arr[..., 3].max() > 0:
                arr = arr.copy()
                arr[..., 3] = 0
                Image.fromarray(arr, "RGBA").save(p, optimize=True)
                count += 1
            print(f"[IDMASK A=0] {p.relative_to(REPO_ROOT)} | R={arr[...,0].mean()/255:.3f} G={arr[...,1].mean()/255:.3f} B={arr[...,2].mean()/255:.3f} A={arr[...,3].mean()/255:.3f}")
    print(f"[OK] Zeroed retro-reflector Alpha channel on {count} Pioneer IDMask PNG(s).")


if __name__ == "__main__":
    process_mrea_textures()
    zero_retroreflector_alpha_on_idmasks()
    update_pioneer_manifests()
