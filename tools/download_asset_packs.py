#!/usr/bin/env python3
"""
Download curated 100% CC0 (Public Domain) starter asset packs for FantisFactory:
  - Poly Haven PBR texture sets (Diffuse, nor_dx, arm @ 1K PNG/JPG)
  - AmbientCG PBR texture packs (1K-PNG.zip)
  - Poly Haven 3D prop models (1K glTF + included binaries/textures)
  - Poly Haven studio HDRI (1K HDR)

Writes assets/packs/manifests/asset_packs_manifest.json and skips already-downloaded files.
"""

from __future__ import annotations

import argparse
import io
import json
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
PH_TEX_DIR = REPO_ROOT / "assets" / "textures" / "pbr_packs" / "polyhaven"
ACG_TEX_DIR = REPO_ROOT / "assets" / "textures" / "pbr_packs" / "ambientcg"
PH_MOD_DIR = REPO_ROOT / "assets" / "packs" / "polyhaven_models"
HDRI_DIR = REPO_ROOT / "assets" / "textures" / "hdri"
MANIFEST_PATH = REPO_ROOT / "assets" / "packs" / "manifests" / "asset_packs_manifest.json"

USER_AGENT = "FantisFactory-AssetDownloader/1.0 (+https://github.com/drakkhis/FantisFactory)"

POLYHAVEN_TEXTURES: list[tuple[str, str]] = [
    ("brown_planks_03", "Tier 0-1 Timber Planks, Mk.1 Rollers, Sawmill"),
    ("bark_brown_01", "Tier 0 Timber Logs & Trees"),
    ("old_stone_wall", "Tier 0-1 Rough Stone, Hearth Burner, Spire Phase 1"),
    ("castle_brick_01", "Tier 1-2 Stone Bloomery, Fire Bricks"),
    ("cobblestone_01", "Tier 2 Dressed Stone, Cobble Mason"),
    ("metal_plate", "Tier 1-2 Wrought Iron Plates, Mk.2 Iron Belts"),
    ("metal_grate_rusty", "Tier 0-2 Bog Iron Grates & Kiln Vents"),
    ("clay_plaster", "Tier 1 Clay/Mortar, Keep Walls, Kilns"),
    ("clay_roof_tiles", "Tier 0-2 The Keep & Workshop Roofs"),
    ("monastery_stone_floor", "Tier 2-7 Dressed Stone & Arcane Sanctuaries"),
    ("brown_leather", "Axe Grips, Bellows, Belt Straps"),
]

AMBIENTCG_TEXTURES: list[tuple[str, str]] = [
    ("Metal047B", "Tier 1-3 Copper / Tarnished Copper Pipes"),
    ("Metal035", "Tier 3 Oxidized Copper & Patina Trim"),
    ("Metal048A", "Tier 3-4 Polished Brass / Sun-Gold Clockwork"),
    ("Metal048B", "Tier 3-4 Aged Brass & Boiler Plating"),
    ("Metal055A", "Tier 3-6 Brushed Forged Steel / Hammered Mithril"),
    ("Rock064", "Tier 0-2 Coal / Dark Basalt / Obsidian Monoliths"),
    ("Marble012", "Tier 6-9 Runed Mithril Stone / Quartz / Celestial Stone"),
]

POLYHAVEN_MODELS: list[tuple[str, str]] = [
    ("Barrel_01", "Cistern / Alchemical barrel base"),
    ("barrel_stove", "Hearth Burner / Bloomery stove kitbash"),
    ("Lantern_01", "Tier 0 Timber Power Post lantern & beacon"),
    ("bench_vice_01", "Tier 0 Stone Workbench vise"),
    ("WoodenTable_01", "Stone Workbench / Scholar's Study table"),
    ("boulder_01", "Rough Stone / Ore node mesh"),
    ("brass_pot_01", "Tier 3-5 Alchemy / Distillation vessel"),
    ("brass_blowtorch", "Tier 3-4 Steampunk brass nozzle/fittings"),
    ("brass_candleholders", "Scholar's Study / Spire hardware"),
    ("book_encyclopedia_set_01", "Scholar's Study MAM & Tier 7 Grimoire"),
]

HDRI_ASSET = ("brown_photostudio_02", "Blender Studio Icon & Turnaround HDRI")


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT})
    return s


def _download_file(sess: requests.Session, url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    r = sess.get(url, timeout=60)
    r.raise_for_status()
    dest.write_bytes(r.content)
    return dest


def download_polyhaven_texture(asset_id: str, usage: str) -> dict[str, Any]:
    sess = _session()
    files = sess.get(f"https://api.polyhaven.com/files/{asset_id}", timeout=30).json()
    out_dir = PH_TEX_DIR / asset_id
    out_dir.mkdir(parents=True, exist_ok=True)

    downloaded: dict[str, str] = {}
    for map_key in ("Diffuse", "nor_dx", "arm"):
        res_block = files.get(map_key, {}).get("1k", {})
        fmt_block = res_block.get("png") or res_block.get("jpg")
        if not fmt_block or "url" not in fmt_block:
            raise RuntimeError(f"Poly Haven texture {asset_id} missing 1k {map_key}")
        url = fmt_block["url"]
        ext = Path(url).suffix or ".png"
        dest = out_dir / f"{asset_id}_{map_key}_1k{ext}"
        _download_file(sess, url, dest)
        downloaded[map_key] = str(dest.relative_to(REPO_ROOT))

    return {
        "id": asset_id,
        "provider": "Poly Haven",
        "license": "CC0",
        "source_url": f"https://polyhaven.com/a/{asset_id}",
        "usage": usage,
        "files": downloaded,
    }


def download_ambientcg_texture(asset_id: str, usage: str) -> dict[str, Any]:
    sess = _session()
    out_dir = ACG_TEX_DIR / asset_id
    out_dir.mkdir(parents=True, exist_ok=True)

    existing_pngs = sorted(out_dir.glob("*.png"))
    if not existing_pngs:
        zip_url = f"https://ambientcg.com/get?file={asset_id}_1K-PNG.zip"
        r = sess.get(zip_url, timeout=90, allow_redirects=True)
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
            for member in zf.infolist():
                if member.is_dir():
                    continue
                name = Path(member.filename).name
                if name.endswith((".png", ".jpg", ".mtlx", ".usdc")):
                    (out_dir / name).write_bytes(zf.read(member.filename))
        existing_pngs = sorted(out_dir.glob("*.png"))

    if not existing_pngs:
        raise RuntimeError(f"AmbientCG texture {asset_id} extracted 0 PNGs")

    return {
        "id": asset_id,
        "provider": "AmbientCG",
        "license": "CC0",
        "source_url": f"https://ambientcg.com/view?id={asset_id}",
        "usage": usage,
        "files": [str(p.relative_to(REPO_ROOT)) for p in existing_pngs],
    }


def download_polyhaven_model(asset_id: str, usage: str) -> dict[str, Any]:
    sess = _session()
    files = sess.get(f"https://api.polyhaven.com/files/{asset_id}", timeout=30).json()
    gltf_entry = files.get("gltf", {}).get("1k", {}).get("gltf")
    if not gltf_entry or "url" not in gltf_entry:
        raise RuntimeError(f"Poly Haven model {asset_id} missing 1k glTF")

    out_dir = PH_MOD_DIR / asset_id
    out_dir.mkdir(parents=True, exist_ok=True)

    main_url = gltf_entry["url"]
    main_name = Path(main_url).name
    main_dest = out_dir / main_name
    _download_file(sess, main_url, main_dest)

    included: list[str] = [str(main_dest.relative_to(REPO_ROOT))]
    for rel_inc, inc_meta in gltf_entry.get("include", {}).items():
        inc_url = inc_meta.get("url")
        if not inc_url:
            continue
        inc_dest = (out_dir / rel_inc).resolve()
        if not str(inc_dest).startswith(str(out_dir.resolve())):
            raise RuntimeError(f"Unsafe include path in {asset_id}: {rel_inc}")
        _download_file(sess, inc_url, inc_dest)
        included.append(str(inc_dest.relative_to(REPO_ROOT)))

    return {
        "id": asset_id,
        "provider": "Poly Haven",
        "license": "CC0",
        "source_url": f"https://polyhaven.com/a/{asset_id}",
        "usage": usage,
        "entrypoint": str(main_dest.relative_to(REPO_ROOT)),
        "files": included,
    }


def download_hdri() -> dict[str, Any]:
    asset_id, usage = HDRI_ASSET
    sess = _session()
    files = sess.get(f"https://api.polyhaven.com/files/{asset_id}", timeout=30).json()
    hdr_meta = files.get("hdri", {}).get("1k", {}).get("hdr")
    if not hdr_meta or "url" not in hdr_meta:
        raise RuntimeError(f"Poly Haven HDRI {asset_id} missing 1k hdr")
    url = hdr_meta["url"]
    dest = HDRI_DIR / f"{asset_id}_1k.hdr"
    _download_file(sess, url, dest)
    return {
        "id": asset_id,
        "provider": "Poly Haven",
        "license": "CC0",
        "source_url": f"https://polyhaven.com/a/{asset_id}",
        "usage": usage,
        "file": str(dest.relative_to(REPO_ROOT)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Download CC0 asset packs for FantisFactory.")
    parser.add_argument("--workers", type=int, default=4, help="Concurrent download threads")
    args = parser.parse_args()

    manifest: dict[str, Any] = {
        "polyhaven_textures": [],
        "ambientcg_textures": [],
        "polyhaven_models": [],
        "hdri": None,
    }

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        ph_tex_futs = {
            pool.submit(download_polyhaven_texture, aid, usage): aid
            for aid, usage in POLYHAVEN_TEXTURES
        }
        acg_futs = {
            pool.submit(download_ambientcg_texture, aid, usage): aid
            for aid, usage in AMBIENTCG_TEXTURES
        }
        ph_mod_futs = {
            pool.submit(download_polyhaven_model, aid, usage): aid
            for aid, usage in POLYHAVEN_MODELS
        }
        hdri_fut = pool.submit(download_hdri)

        for fut in as_completed(ph_tex_futs):
            res = fut.result()
            manifest["polyhaven_textures"].append(res)
            print(f"[OK] Poly Haven texture: {res['id']}")

        for fut in as_completed(acg_futs):
            res = fut.result()
            manifest["ambientcg_textures"].append(res)
            print(f"[OK] AmbientCG texture:  {res['id']}")

        for fut in as_completed(ph_mod_futs):
            res = fut.result()
            manifest["polyhaven_models"].append(res)
            print(f"[OK] Poly Haven model:   {res['id']} ({len(res['files'])} files)")

        manifest["hdri"] = hdri_fut.result()
        print(f"[OK] Poly Haven HDRI:    {manifest['hdri']['id']}")

    manifest["polyhaven_textures"].sort(key=lambda x: x["id"])
    manifest["ambientcg_textures"].sort(key=lambda x: x["id"])
    manifest["polyhaven_models"].sort(key=lambda x: x["id"])

    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Saved asset pack manifest -> {MANIFEST_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
