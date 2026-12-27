#!/usr/bin/env python3
"""
Normalize downloaded CC0 Poly Haven and AmbientCG PBR texture packs into
Unreal Engine 5 ready texture sets under assets/textures/ue_ready/<id>/:
  - T_<id>_BaseColor.png (RGB/RGBA sRGB)
  - T_<id>_NormalDX.png  (DirectX normal map, untouched -Y green channel)
  - T_<id>_ORM.png       (R = Ambient Occlusion, G = Roughness, B = Metallic)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
POLYHAVEN_DIR = REPO_ROOT / "assets" / "textures" / "pbr_packs" / "polyhaven"
AMBIENTCG_DIR = REPO_ROOT / "assets" / "textures" / "pbr_packs" / "ambientcg"
UE_READY_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready"
MANIFEST_OUT = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_ready_textures.json"


def _find_first(folder: Path, patterns: tuple[str, ...]) -> Optional[Path]:
    for pat in patterns:
        hits = sorted(folder.glob(pat))
        if hits:
            return hits[0]
    return None


def _load_gray(path: Optional[Path], size: tuple[int, int], default_val: int) -> np.ndarray:
    if path is None or not path.exists():
        return np.full((size[1], size[0]), default_val, dtype=np.uint8)
    with Image.open(path) as img:
        if img.size != size:
            img = img.resize(size, Image.Resampling.BILINEAR)
        arr = np.asarray(img.convert("L"), dtype=np.uint8)
    return arr


def _save_rgb_or_rgba(src: Path, dest: Path) -> tuple[int, int]:
    with Image.open(src) as img:
        out = img.convert("RGBA") if "A" in img.getbands() else img.convert("RGB")
        out.save(dest, format="PNG")
        return out.size


def _pack_polyhaven(pack_dir: Path, out_dir: Path) -> dict[str, str]:
    asset_id = pack_dir.name
    diffuse = _find_first(pack_dir, ("*diff*.*", "*Diffuse*.*", "*_col*.*"))
    normal_dx = _find_first(pack_dir, ("*nor_dx*.*", "*NormalDX*.*"))
    arm = _find_first(pack_dir, ("*arm*.*", "*ARM*.*"))

    if not diffuse or not normal_dx:
        raise FileNotFoundError(
            f"Poly Haven pack '{asset_id}' missing Diffuse or NormalDX in {pack_dir}"
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    bc_dest = out_dir / f"T_{asset_id}_BaseColor.png"
    nx_dest = out_dir / f"T_{asset_id}_NormalDX.png"
    orm_dest = out_dir / f"T_{asset_id}_ORM.png"

    size = _save_rgb_or_rgba(diffuse, bc_dest)
    # DirectX normal map: keep green channel as-is for UE5.
    with Image.open(normal_dx) as img:
        if img.size != size:
            img = img.resize(size, Image.Resampling.BILINEAR)
        img.convert("RGB").save(nx_dest, format="PNG")

    if arm and arm.exists():
        # Poly Haven ARM channel order is already R=AO, G=Roughness, B=Metalness.
        with Image.open(arm) as img:
            if img.size != size:
                img = img.resize(size, Image.Resampling.BILINEAR)
            img.convert("RGB").save(orm_dest, format="PNG")
    else:
        ao = _load_gray(_find_first(pack_dir, ("*ao*.*", "*AO*.*")), size, 255)
        rough = _load_gray(_find_first(pack_dir, ("*rough*.*", "*Rough*.*")), size, 180)
        metal = np.zeros((size[1], size[0]), dtype=np.uint8)
        Image.fromarray(np.stack([ao, rough, metal], axis=-1), mode="RGB").save(orm_dest, format="PNG")

    return {
        "id": asset_id,
        "source": "polyhaven",
        "base_color": str(bc_dest.relative_to(REPO_ROOT)),
        "normal_dx": str(nx_dest.relative_to(REPO_ROOT)),
        "orm": str(orm_dest.relative_to(REPO_ROOT)),
    }


def _pack_ambientcg(pack_dir: Path, out_dir: Path) -> dict[str, str]:
    asset_id = pack_dir.name
    color = _find_first(pack_dir, ("*Color*.png", "*Color*.jpg"))
    normal_dx = _find_first(pack_dir, ("*NormalDX*.png", "*NormalDX*.jpg"))
    ao_path = _find_first(pack_dir, ("*AmbientOcclusion*.png", "*AmbientOcclusion*.jpg"))
    rough_path = _find_first(pack_dir, ("*Roughness*.png", "*Roughness*.jpg"))
    metal_path = _find_first(pack_dir, ("*Metalness*.png", "*Metalness*.jpg"))

    if not color or not normal_dx or not rough_path:
        raise FileNotFoundError(
            f"AmbientCG pack '{asset_id}' missing Color/NormalDX/Roughness in {pack_dir}"
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    bc_dest = out_dir / f"T_{asset_id}_BaseColor.png"
    nx_dest = out_dir / f"T_{asset_id}_NormalDX.png"
    orm_dest = out_dir / f"T_{asset_id}_ORM.png"

    size = _save_rgb_or_rgba(color, bc_dest)
    with Image.open(normal_dx) as img:
        if img.size != size:
            img = img.resize(size, Image.Resampling.BILINEAR)
        img.convert("RGB").save(nx_dest, format="PNG")

    ao = _load_gray(ao_path, size, 255)
    rough = _load_gray(rough_path, size, 180)
    metal = _load_gray(metal_path, size, 0)
    orm = np.stack([ao, rough, metal], axis=-1)
    Image.fromarray(orm, mode="RGB").save(orm_dest, format="PNG")

    return {
        "id": asset_id,
        "source": "ambientcg",
        "base_color": str(bc_dest.relative_to(REPO_ROOT)),
        "normal_dx": str(nx_dest.relative_to(REPO_ROOT)),
        "orm": str(orm_dest.relative_to(REPO_ROOT)),
    }


def pack_all() -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    UE_READY_DIR.mkdir(parents=True, exist_ok=True)

    if POLYHAVEN_DIR.exists():
        for d in sorted(p for p in POLYHAVEN_DIR.iterdir() if p.is_dir()):
            entries.append(_pack_polyhaven(d, UE_READY_DIR / d.name))
            print(f"[UE-READY] Poly Haven: {d.name}")

    if AMBIENTCG_DIR.exists():
        for d in sorted(p for p in AMBIENTCG_DIR.iterdir() if p.is_dir()):
            entries.append(_pack_ambientcg(d, UE_READY_DIR / d.name))
            print(f"[UE-READY] AmbientCG:  {d.name}")

    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.write_text(json.dumps({"materials": entries}, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(entries)} UE-ready PBR material sets -> {MANIFEST_OUT.relative_to(REPO_ROOT)}")
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description="Pack Poly Haven and AmbientCG PBR maps into UE5 ORM sets.")
    parser.add_argument("--dry-run", action="store_true", help="List detected source packs without writing output.")
    args = parser.parse_args()

    if args.dry_run:
        ph = [p.name for p in sorted(POLYHAVEN_DIR.iterdir()) if p.is_dir()] if POLYHAVEN_DIR.exists() else []
        acg = [p.name for p in sorted(AMBIENTCG_DIR.iterdir()) if p.is_dir()] if AMBIENTCG_DIR.exists() else []
        print(f"Poly Haven packs ({len(ph)}): {ph}")
        print(f"AmbientCG packs ({len(acg)}): {acg}")
        return 0

    pack_all()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
