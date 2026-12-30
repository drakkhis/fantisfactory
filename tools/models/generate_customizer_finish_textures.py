#!/usr/bin/env python3
"""
Generate 16 new 2048x2048 seamlessly tiling PBR material finish texture sets
(6 Woods, 5 Stones, 5 Metals) for FantisFactory's 4-Channel Customizer Material Finishes
using local Comfy Tatami (`tatami-pbr` on port 8188).

Outputs (promoted):
  assets/textures/customizer_finishes/<slug>/T_FF_Cust_<Slug>_BaseColor.png (2048x2048 sRGB)
  assets/textures/customizer_finishes/<slug>/T_FF_Cust_<Slug>_NormalDX.png  (2048x2048 DirectX -Y)
  assets/textures/customizer_finishes/<slug>/T_FF_Cust_<Slug>_ORM.png       (2048x2048 R=AO G=Rough B=Metal)

QA contact sheets:
  assets/textures/customizer_finishes/qa/QA_woods.png
  assets/textures/customizer_finishes/qa/QA_stones.png
  assets/textures/customizer_finishes/qa/QA_metals.png
  assets/textures/customizer_finishes/qa/QA_All_16_Finishes.png

Usage:
  .venv/bin/python tools/models/generate_customizer_finish_textures.py --all --auto-start --stop-if-started
  .venv/bin/python tools/models/generate_customizer_finish_textures.py --names Wood_Redwood Stone_Sandstone --force
  .venv/bin/python tools/models/generate_customizer_finish_textures.py --recalibrate-only
"""

from __future__ import annotations

import argparse
import importlib.machinery
import importlib.util
import json
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_ROOT = REPO_ROOT / "assets" / "textures" / "customizer_finishes"
STAGING_ROOT = OUT_ROOT / "staging"
QA_ROOT = OUT_ROOT / "qa"
TATAMI_CLI = Path("/home/drakkhis/.local/bin/tatami-pbr")
TATAMI_BASE_DIR = Path("/mnt/Workspace/AI/tatami-pbr")
COMFY_URL = "http://127.0.0.1:8188"


@dataclass(frozen=True)
class FinishSpec:
    slug: str             # e.g. Wood_GoldenPine
    category: str         # woods | stones | metals
    display_name: str
    prompt: str
    negative_extra: str
    seed: int
    size: int = 2048
    metallic_mode: str = "dielectric"  # dielectric | metal_pure
    metal_base: float = 0.0
    roughness_range: tuple[float, float] = (0.50, 0.86)
    target_luma: float | None = None
    luma_strength: float = 0.0
    tint_rgb: tuple[float, float, float] | None = None
    tint_strength: float = 0.0
    saturation_scale: float = 1.0
    equalize_lighting: float = 0.72
    heal_seams: bool = False


FINISHES: list[FinishSpec] = [
    # =========================================================================
    # WOODS (6 new 2048x2048 seamless horizontal-grain planks/beams)
    # =========================================================================
    FinishSpec(
        slug="Wood_GoldenPine",
        category="woods",
        display_name="Golden Pine",
        prompt=(
            "flat evenly lit horizontal golden honey-blonde pine wood planks texture top-down orthographic closeup, "
            "warm pale amber-yellow knotty pine timber grain with delicate darker growth rings and tight clean plank joints, "
            "matte hand-planed carpentry lumber from edge to edge, photorealistic Quixel Megascans natural pine wood planks"
        ),
        negative_extra="vertical planks, dark brown, mahogany, red, grey, painted, varnish gloss, nails, metal, bricks, stone, diagonal",
        seed=51011,
        metallic_mode="dielectric",
        roughness_range=(0.52, 0.84),
        target_luma=0.58,
        luma_strength=0.40,
        tint_rgb=(0.76, 0.56, 0.30),
        tint_strength=0.28,
        equalize_lighting=0.72,
    ),
    FinishSpec(
        slug="Wood_SilverMaple",
        category="woods",
        display_name="Silver Maple",
        prompt=(
            "flat evenly lit horizontal pale cream-amber silver maple wood planks texture top-down orthographic closeup, "
            "smooth silky fine-grained light honey-cream hardwood timber with subtle wavy satin grain figures and tight joinery, "
            "clean medieval artisan workshop maple lumber edge to edge, photorealistic Quixel Megascans maple wood"
        ),
        negative_extra="vertical planks, heavy knots, dark brown, orange, red, rustic rotten, rough bark, metal, stone, diagonal",
        seed=51023,
        metallic_mode="dielectric",
        roughness_range=(0.48, 0.78),
        target_luma=0.66,
        luma_strength=0.42,
        tint_rgb=(0.82, 0.70, 0.52),
        tint_strength=0.26,
        equalize_lighting=0.72,
    ),
    FinishSpec(
        slug="Wood_Redwood",
        category="woods",
        display_name="Rich Redwood",
        prompt=(
            "flat evenly lit horizontal rich russet-red western redwood cedar timber planks texture top-down orthographic closeup, "
            "deep warm reddish-copper heartwood with straight tight fibrous wood grain and clean seasoned plank seams, "
            "noble forest redwood carpentry lumber from edge to edge, photorealistic Quixel Megascans redwood planks"
        ),
        negative_extra="vertical planks, bright neon red, pink, painted, dark black, grey, glossy plastic, metal, stone, diagonal",
        seed=51037,
        metallic_mode="dielectric",
        roughness_range=(0.52, 0.84),
        target_luma=0.34,
        luma_strength=0.42,
        tint_rgb=(0.56, 0.22, 0.14),
        tint_strength=0.36,
        equalize_lighting=0.72,
    ),
    FinishSpec(
        slug="Wood_PaleBirch",
        category="woods",
        display_name="Pale Birch",
        prompt=(
            "flat evenly lit horizontal pale Nordic ivory-cream birch wood planks texture top-down orthographic closeup, "
            "very light cool-cream smooth Scandinavian birch lumber with delicate fine tan grain lines and tight carpentry seams, "
            "bright pale natural hardwood planks edge to edge, photorealistic Quixel Megascans pale birch wood"
        ),
        negative_extra="vertical planks, birch bark, black spots, dark brown, yellow orange, red, rustic weathered, metal, stone, diagonal",
        seed=51049,
        metallic_mode="dielectric",
        roughness_range=(0.48, 0.80),
        target_luma=0.76,
        luma_strength=0.45,
        tint_rgb=(0.86, 0.81, 0.71),
        tint_strength=0.26,
        equalize_lighting=0.74,
    ),
    FinishSpec(
        slug="Wood_SmokedEbony",
        category="woods",
        display_name="Smoked Ebony",
        prompt=(
            "flat evenly lit horizontal dark smoked ebony and shou sugi ban charred timber planks texture top-down orthographic closeup, "
            "deep espresso-charcoal blackened hardwood with crisp raised wood grain ridges and fine dark plank joints, "
            "rich dark artisanal smoked timber edge to edge, photorealistic Quixel Megascans charred dark ebony wood"
        ),
        negative_extra="vertical planks, solid pure black, ash, fire, embers, orange, bright brown, grey concrete, metal, stone, diagonal",
        seed=51061,
        metallic_mode="dielectric",
        roughness_range=(0.54, 0.86),
        target_luma=0.14,
        luma_strength=0.48,
        tint_rgb=(0.17, 0.14, 0.12),
        tint_strength=0.30,
        equalize_lighting=0.72,
    ),
    FinishSpec(
        slug="Wood_Driftwood",
        category="woods",
        display_name="Weathered Driftwood",
        prompt=(
            "flat evenly lit horizontal weathered silver-grey coastal driftwood planks texture top-down orthographic closeup, "
            "sun-bleached cool pewter-grey weathered timber with fibrous raised weathered grain and seasoned plank seams, "
            "aged maritime silvered wood planks edge to edge, photorealistic Quixel Megascans weathered grey driftwood"
        ),
        negative_extra="vertical planks, warm orange, brown, red, green moss, wet, shiny, metal, stone, diagonal, rotten holes",
        seed=51073,
        metallic_mode="dielectric",
        roughness_range=(0.64, 0.92),
        target_luma=0.48,
        luma_strength=0.42,
        tint_rgb=(0.52, 0.51, 0.49),
        tint_strength=0.30,
        saturation_scale=0.65,
        equalize_lighting=0.74,
    ),
    # =========================================================================
    # STONES (5 new 2048x2048 seamless masonry/ashlar stone textures)
    # =========================================================================
    FinishSpec(
        slug="Stone_Sandstone",
        category="stones",
        display_name="Warm Sandstone",
        prompt=(
            "flat evenly lit warm golden-ochre cut sandstone ashlar masonry wall texture top-down orthographic closeup, "
            "running-bond rectangular desert limestone and honey sandstone blocks with fine sedimentary grain and recessed lime mortar joints, "
            "medieval citadel dressed sandstone stonework edge to edge, photorealistic Quixel Megascans sandstone masonry"
        ),
        negative_extra="grey, dark black, red brick, moss, green, pebbles, cobbles, wood, metal, glossy, wet, large cracks",
        seed=52019,
        metallic_mode="dielectric",
        roughness_range=(0.68, 0.94),
        target_luma=0.58,
        luma_strength=0.42,
        tint_rgb=(0.76, 0.62, 0.40),
        tint_strength=0.32,
        equalize_lighting=0.74,
    ),
    FinishSpec(
        slug="Stone_RedGranite",
        category="stones",
        display_name="Red Granite",
        prompt=(
            "flat evenly lit carved dwarven red-terracotta speckled granite ashlar stone blocks texture top-down orthographic closeup, "
            "dressed rose-russet granite stonework with fine mineral feldspar speckles and crisp narrow dark mortar lines, "
            "sturdy fortress red granite masonry edge to edge, photorealistic Quixel Megascans red granite stone blocks"
        ),
        negative_extra="clay brick, bright neon red, pink plastic, wood, metal, glossy polished mirror, moss, cobbles, mud",
        seed=52031,
        metallic_mode="dielectric",
        roughness_range=(0.62, 0.90),
        target_luma=0.38,
        luma_strength=0.42,
        tint_rgb=(0.56, 0.34, 0.28),
        tint_strength=0.34,
        equalize_lighting=0.74,
    ),
    FinishSpec(
        slug="Stone_BlueSlate",
        category="stones",
        display_name="Blue-Grey Slate",
        prompt=(
            "flat evenly lit cool blue-grey cleft slate ashlar flagstone masonry texture top-down orthographic closeup, "
            "crisp layered steel-blue charcoal slate blocks with subtle split-shale laminar grain and tight dark stone joints, "
            "refined medieval slate stonework edge to edge, photorealistic Quixel Megascans blue-grey slate stone"
        ),
        negative_extra="roof shingles overlapping, brown, warm yellow, red, bright cyan, wood, metal, pebbles, moss, glossy wet",
        seed=52043,
        metallic_mode="dielectric",
        roughness_range=(0.58, 0.88),
        target_luma=0.34,
        luma_strength=0.42,
        tint_rgb=(0.34, 0.40, 0.48),
        tint_strength=0.34,
        equalize_lighting=0.74,
    ),
    FinishSpec(
        slug="Stone_MossyStone",
        category="stones",
        display_name="Mossy Ancient Stone",
        prompt=(
            "flat evenly lit weathered ancient grey castle stone masonry with subtle dark forest-green velvet moss tucked in mortar crevices, "
            "top-down orthographic closeup, aged cut granite and limestone blocks with natural patina and restrained earthy moss seams, "
            "photorealistic Quixel Megascans mossy medieval castle stone wall"
        ),
        negative_extra="grass lawn, leaves, vines hanging, neon green, overgrown jungle, bricks, wood, metal, wet puddles, shiny",
        seed=52057,
        metallic_mode="dielectric",
        roughness_range=(0.68, 0.95),
        target_luma=0.36,
        luma_strength=0.40,
        tint_rgb=(0.38, 0.44, 0.35),
        tint_strength=0.22,
        equalize_lighting=0.70,
    ),
    FinishSpec(
        slug="Stone_ObsidianAshlar",
        category="stones",
        display_name="Obsidian Ashlar",
        prompt=(
            "flat evenly lit carved volcanic satin-black obsidian ashlar stone blocks texture top-down orthographic closeup, "
            "precision-dressed jet-black basaltic obsidian masonry with subtle conchoidal mineral sheen and fine dark charcoal mortar joints, "
            "arcane fortress volcanic black stone edge to edge, photorealistic Quixel Megascans black volcanic ashlar stone"
        ),
        negative_extra="purple glow, lava, fire, cracks glowing, white marble, brown, wood, metal rivets, mirror reflection, pure flat black",
        seed=52069,
        metallic_mode="dielectric",
        roughness_range=(0.36, 0.68),
        target_luma=0.13,
        luma_strength=0.46,
        tint_rgb=(0.14, 0.145, 0.165),
        tint_strength=0.30,
        equalize_lighting=0.74,
    ),
    # =========================================================================
    # METALS (5 new 2048x2048 seamless isotropic forged/brushed alloy surfaces)
    # =========================================================================
    FinishSpec(
        slug="Metal_ForgedBronze",
        category="metals",
        display_name="Forged Bronze",
        prompt=(
            "flat evenly lit raw antique forged warm chestnut-bronze metal surface macro closeup, "
            "fine isotropic hand-hammered dark bronze alloy micro-grain with delicate warm burnished copper-brown patina and micro-scratches, "
            "uniform unsegmented solid bronze metal edge to edge, photorealistic Quixel Megascans aged forged bronze"
        ),
        negative_extra="panels, plates, seams, bolts, rivets, grid, tiles, squares, frame, bright yellow gold, green verdigris, wood, stripes",
        seed=53017,
        metallic_mode="metal_pure",
        metal_base=0.92,
        roughness_range=(0.28, 0.56),
        target_luma=0.42,
        luma_strength=0.44,
        tint_rgb=(0.60, 0.40, 0.22),
        tint_strength=0.36,
        equalize_lighting=0.78,
    ),
    FinishSpec(
        slug="Metal_AgedPewter",
        category="metals",
        display_name="Aged Pewter",
        prompt=(
            "flat evenly lit raw aged satin pewter and medieval tin metal surface macro closeup, "
            "soft matte cool silver-grey pewter alloy with subtle mottled age tarnish, fine directional hand-burnished micro-scratches, "
            "uniform unsegmented solid pewter metal edge to edge, photorealistic Quixel Megascans satin aged pewter"
        ),
        negative_extra="panels, plates, seams, bolts, rivets, grid, tiles, squares, chrome mirror, bright blue, gold, rust, wood, stripes",
        seed=53029,
        metallic_mode="metal_pure",
        metal_base=0.88,
        roughness_range=(0.34, 0.62),
        target_luma=0.58,
        luma_strength=0.44,
        tint_rgb=(0.60, 0.61, 0.62),
        tint_strength=0.34,
        saturation_scale=0.35,
        equalize_lighting=0.78,
    ),
    FinishSpec(
        slug="Metal_BluedSteel",
        category="metals",
        display_name="Blued Tempered Steel",
        prompt=(
            "flat evenly lit raw unsegmented continuous sheet of blued tempered gunmetal steel metal macro closeup, "
            "smooth continuous isotropic forged dark indigo-blue steel surface with fine brushed micro-scratches and subtle mottled heat-blue sheen, "
            "solid unbroken bare metal alloy from edge to edge, photorealistic Quixel Megascans raw brushed blued steel"
        ),
        negative_extra="bricks, masonry, stone blocks, wall, mortar, cobblestone, panels, plates, seams, grooves, lines, joints, bolts, rivets, grid, tiles, squares, bright neon blue, cyan, paint, rust, wood, stripes",
        seed=53991,
        metallic_mode="metal_pure",
        metal_base=0.93,
        roughness_range=(0.24, 0.50),
        target_luma=0.26,
        luma_strength=0.46,
        tint_rgb=(0.22, 0.28, 0.42),
        tint_strength=0.40,
        equalize_lighting=0.78,
    ),
    FinishSpec(
        slug="Metal_Damascus",
        category="metals",
        display_name="Blackened Damascus",
        prompt=(
            "flat evenly lit raw blackened Damascus folded steel metal surface macro closeup, "
            "delicate organic wavy acid-etched dark charcoal and gunmetal-silver watered-steel grain layers flowing seamlessly, "
            "uniform unsegmented forged Damascus blade steel edge to edge, photorealistic Quixel Megascans Damascus steel"
        ),
        negative_extra="panels, plates, seams, bolts, rivets, grid, tiles, squares, high contrast zebra, wood, gold, rust, colorful",
        seed=53053,
        metallic_mode="metal_pure",
        metal_base=0.94,
        roughness_range=(0.22, 0.48),
        target_luma=0.28,
        luma_strength=0.45,
        tint_rgb=(0.30, 0.31, 0.34),
        tint_strength=0.30,
        saturation_scale=0.35,
        equalize_lighting=0.76,
    ),
    FinishSpec(
        slug="Metal_Orichalcum",
        category="metals",
        display_name="Orichalcum Rose Gold",
        prompt=(
            "flat evenly lit raw brushed rose-gold orichalcum alloy metal surface macro closeup, "
            "warm luminous rosy-pinkish copper-gold metallic luster with delicate fine directional brushing and subtle hand-forged grain, "
            "uniform unsegmented noble rose-gold metal edge to edge, photorealistic Quixel Megascans brushed rose gold"
        ),
        negative_extra="panels, plates, seams, bolts, rivets, grid, tiles, squares, hot pink, magenta, bright yellow gold, green patina, wood",
        seed=53067,
        metallic_mode="metal_pure",
        metal_base=0.95,
        roughness_range=(0.20, 0.44),
        target_luma=0.64,
        luma_strength=0.42,
        tint_rgb=(0.86, 0.56, 0.48),
        tint_strength=0.36,
        equalize_lighting=0.78,
    ),
]

SPEC_BY_SLUG = {f.slug: f for f in FINISHES}


def _load_rgb_f32(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0


def _load_gray_f32(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("L"), dtype=np.float32) / 255.0


def _save_rgb_u8(arr: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    u8 = np.clip(arr * 255.0, 0.0, 255.0).round().astype(np.uint8)
    Image.fromarray(u8, mode="RGB").save(path, optimize=True)


def _edge_wrap_diff(arr: np.ndarray) -> float:
    top_bot = float(np.abs(arr[0, :, :] - arr[-1, :, :]).mean())
    left_right = float(np.abs(arr[:, 0, :] - arr[:, -1, :]).mean())
    return round(0.5 * (top_bot + left_right), 4)


def _load_tatami_modules():
    if str(TATAMI_BASE_DIR) not in sys.path:
        sys.path.insert(0, str(TATAMI_BASE_DIR))
    import tatami_workflows

    loader = importlib.machinery.SourceFileLoader("tatami_cli_mod", str(TATAMI_BASE_DIR / "tatami-pbr"))
    spec_mod = importlib.util.spec_from_loader(loader.name, loader)
    assert spec_mod is not None
    tmod = importlib.util.module_from_spec(spec_mod)
    loader.exec_module(tmod)
    return tatami_workflows, tmod


def _is_comfy_up(tmod: Any) -> bool:
    try:
        return bool(tmod.is_comfy_running(COMFY_URL))
    except Exception:
        import urllib.request
        try:
            with urllib.request.urlopen(f"{COMFY_URL}/system_stats", timeout=3) as r:
                return r.status == 200
        except Exception:
            return False


def _ensure_comfy_running(tmod: Any, auto_start: bool) -> bool:
    if _is_comfy_up(tmod):
        print(f"[COMFY] Already running at {COMFY_URL}")
        return False
    if not auto_start:
        raise RuntimeError(f"ComfyUI is not running at {COMFY_URL} (pass --auto-start)")
    print(f"[COMFY] Starting ComfyUI via {TATAMI_CLI} start-comfy ...")
    subprocess.run([str(TATAMI_CLI), "start-comfy", "--comfy-url", COMFY_URL], check=True)
    return True


def _stop_comfy() -> None:
    print("[COMFY] Stopping ComfyUI...")
    subprocess.run([str(TATAMI_CLI), "stop-comfy"], check=False)


def _run_spec(spec: FinishSpec, force: bool = False) -> dict[str, Any]:
    sdir = STAGING_ROOT / spec.slug
    raw_dir = sdir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    stem = f"T_FF_Cust_{spec.slug}"

    bc_raw = raw_dir / f"{stem}_BaseColor.png"
    n_raw = raw_dir / f"{stem}_Normal.png"
    ao_raw = raw_dir / f"{stem}_AO.png"
    r_raw = raw_dir / f"{stem}_Roughness.png"
    src_raw = raw_dir / f"{stem}_source.png"

    if not force and all(p.is_file() for p in (bc_raw, n_raw, ao_raw, r_raw)):
        with Image.open(bc_raw) as im:
            if im.size == (spec.size, spec.size):
                print(f"[SKIP-RAW] {spec.slug} already generated at {spec.size}px")
                return {"skipped": True, "size": spec.size}

    tatami_workflows, tmod = _load_tatami_modules()
    neg = (
        "perspective, angled view, horizon, sky, harsh directional shadow, spotlight, vignette, "
        "border, frame, watermark, text, logo, blurry, low resolution, depth of field"
    )
    if spec.negative_extra:
        neg = f"{neg}, {spec.negative_extra}"

    t0 = time.monotonic()
    if force or not src_raw.is_file():
        print(f"[STAGE 1/2] {spec.slug}: SDXL 1024px seamless source (seed={spec.seed})...")
        t2i_graph = tatami_workflows.build_t2i_seamless_prompt(
            spec.prompt,
            f"ff_cust_{spec.slug.lower()}",
            generator="sdxl",
            size=1024,
            seed=spec.seed,
            steps=28,
            negative_prompt=neg,
            tile_x=True,
            tile_y=True,
            seam_check=False,
            output_prefix_dir="tatami_pbr",
        )
        t2i_hist = tmod.submit_and_wait(COMFY_URL, t2i_graph, timeout=600)
        src_items = t2i_hist.get("outputs", {}).get("10", {}).get("images")
        if not src_items:
            raise RuntimeError(f"{spec.slug}: Stage 1 SDXL produced no image")
        tmod.download_output_file(COMFY_URL, src_items[0], src_raw)
        tmod.free_comfy_vram(COMFY_URL)

    print(f"[STAGE 2/2] {spec.slug}: Comfy Tatami 5-map PBR extraction @ {spec.size}px...")
    cmd = [
        str(TATAMI_CLI),
        "from-image",
        "--input",
        str(src_raw),
        "--name",
        stem,
        "--out-dir",
        str(raw_dir),
        "--resize",
        str(spec.size),
        "--normal-format",
        "dx",
        "--seam-check",
        "--comfy-url",
        COMFY_URL,
        "--timeout",
        "1200",
    ]
    subprocess.run(cmd, check=True)
    return {"skipped": False, "size": spec.size, "elapsed_s": round(time.monotonic() - t0, 1)}


def calibrate_and_promote(spec: FinishSpec) -> dict[str, Any]:
    sdir = STAGING_ROOT / spec.slug
    raw_dir = sdir / "raw"
    dest_dir = OUT_ROOT / spec.slug
    dest_dir.mkdir(parents=True, exist_ok=True)
    stem = f"T_FF_Cust_{spec.slug}"

    bc = _load_rgb_f32(raw_dir / f"{stem}_BaseColor.png")
    ndx = _load_rgb_f32(raw_dir / f"{stem}_Normal.png")
    ao = _load_gray_f32(raw_dir / f"{stem}_AO.png")
    rough = _load_gray_f32(raw_dir / f"{stem}_Roughness.png")

    if bc.shape[0] != spec.size or bc.shape[1] != spec.size:
        def _rs(path: Path, mode: str) -> np.ndarray:
            with Image.open(path) as im:
                im2 = im.convert(mode).resize((spec.size, spec.size), Image.Resampling.LANCZOS)
                return np.asarray(im2, dtype=np.float32) / 255.0

        bc = _rs(raw_dir / f"{stem}_BaseColor.png", "RGB")
        ndx = _rs(raw_dir / f"{stem}_Normal.png", "RGB")
        ao = _rs(raw_dir / f"{stem}_AO.png", "L")
        rough = _rs(raw_dir / f"{stem}_Roughness.png", "L")

    bc_cal = bc.copy()
    if spec.equalize_lighting > 0.0:
        luma_map = 0.2126 * bc_cal[..., 0] + 0.7152 * bc_cal[..., 1] + 0.0722 * bc_cal[..., 2]
        h, w = luma_map.shape
        fy = np.fft.fftfreq(h)[:, None]
        fx = np.fft.fftfreq(w)[None, :]
        sigma_f = 2.2 / float(min(h, w))
        lp_mask = np.exp(-0.5 * ((fx * fx + fy * fy) / (sigma_f * sigma_f)))
        low_luma = np.real(np.fft.ifft2(np.fft.fft2(luma_map) * lp_mask)).astype(np.float32)
        mean_l = max(float(luma_map.mean()), 0.03)
        gain = np.clip(mean_l / np.maximum(low_luma, 0.04), 0.65, 1.55)
        gain_blend = 1.0 * (1.0 - spec.equalize_lighting) + gain * spec.equalize_lighting
        bc_cal = np.clip(bc_cal * gain_blend[..., None], 0.0, 1.0)

    if abs(spec.saturation_scale - 1.0) > 1e-3:
        luma = 0.2126 * bc_cal[..., 0] + 0.7152 * bc_cal[..., 1] + 0.0722 * bc_cal[..., 2]
        bc_cal = np.clip(luma[..., None] + (bc_cal - luma[..., None]) * spec.saturation_scale, 0.0, 1.0)

    if spec.target_luma is not None and spec.luma_strength > 0.0:
        cur_luma = float((0.2126 * bc_cal[..., 0] + 0.7152 * bc_cal[..., 1] + 0.0722 * bc_cal[..., 2]).mean())
        if cur_luma > 1e-4:
            desired = cur_luma * (1.0 - spec.luma_strength) + spec.target_luma * spec.luma_strength
            gamma = float(np.clip(np.log(max(desired, 0.02)) / np.log(max(cur_luma, 0.02)), 0.45, 2.4))
            bc_cal = np.clip(np.power(np.maximum(bc_cal, 1e-5), gamma), 0.0, 1.0)

    if spec.tint_rgb is not None and spec.tint_strength > 0.0:
        cur_mean = np.maximum(bc_cal.mean(axis=(0, 1)), 0.03)
        tgt = np.array(spec.tint_rgb, dtype=np.float32)
        ratio = np.clip(tgt / cur_mean, 0.45, 2.2)
        blended_ratio = 1.0 * (1.0 - spec.tint_strength) + ratio * spec.tint_strength
        bc_cal = np.clip(bc_cal * blended_ratio[None, None, :], 0.0, 1.0)

    ao_cal = np.clip(ao, 0.20, 1.0)

    r_lo, r_hi = spec.roughness_range
    p5, p95 = float(np.percentile(rough, 5)), float(np.percentile(rough, 95))
    if p95 - p5 > 0.04:
        r_norm = np.clip((rough - p5) / (p95 - p5), 0.0, 1.0)
        r_stretched = r_lo + r_norm * (r_hi - r_lo)
        r_abs_clamped = np.clip(rough, r_lo, r_hi)
        rough_cal = np.clip(0.55 * r_abs_clamped + 0.45 * r_stretched, r_lo, r_hi)
    else:
        rough_cal = np.clip(rough, r_lo, r_hi)

    if spec.metallic_mode == "dielectric":
        metal = np.zeros_like(ao_cal, dtype=np.float32)
    elif spec.metallic_mode == "metal_pure":
        crevice_factor = np.clip((ao_cal - 0.30) / 0.55, 0.0, 1.0)
        grime_penalty = np.clip((rough_cal - 0.72) / 0.28, 0.0, 1.0) * 0.25
        metal = np.clip(spec.metal_base * (0.72 + 0.28 * crevice_factor) - grime_penalty, 0.55, 0.98)
    else:
        raise ValueError(f"Unknown metallic_mode: {spec.metallic_mode}")

    n_vec = ndx * 2.0 - 1.0
    n_vec[..., 2] = np.maximum(n_vec[..., 2], 0.14)
    n_len = np.sqrt(np.sum(n_vec * n_vec, axis=-1, keepdims=True) + 1e-8)
    ndx_cal = np.clip((n_vec / n_len) * 0.5 + 0.5, 0.0, 1.0)

    orm = np.stack([ao_cal, rough_cal, metal], axis=-1)

    bc_out = dest_dir / f"{stem}_BaseColor.png"
    n_out = dest_dir / f"{stem}_NormalDX.png"
    orm_out = dest_dir / f"{stem}_ORM.png"
    _save_rgb_u8(bc_cal, bc_out)
    _save_rgb_u8(ndx_cal, n_out)
    _save_rgb_u8(orm, orm_out)

    # Write rolled seam-check image for calibrated BaseColor
    rolled = np.roll(bc_cal, shift=(bc_cal.shape[0] // 2, bc_cal.shape[1] // 2), axis=(0, 1))
    _save_rgb_u8(rolled, sdir / f"{stem}_seam_cal.png")

    stats = {
        "slug": spec.slug,
        "display_name": spec.display_name,
        "category": spec.category,
        "size": spec.size,
        "edge_diff_bc": _edge_wrap_diff(bc_cal),
        "edge_diff_n": _edge_wrap_diff(ndx_cal),
        "bc_mean": [round(float(x), 3) for x in bc_cal.mean(axis=(0, 1))],
        "ao_mean": round(float(ao_cal.mean()), 3),
        "rough_mean": round(float(rough_cal.mean()), 3),
        "metal_mean": round(float(metal.mean()), 3),
        "normal_z_mean": round(float(ndx_cal[..., 2].mean()), 3),
    }
    (sdir / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(
        f"[CAL] {spec.slug:22s} | {spec.size}px | edge={stats['edge_diff_bc']:.4f} | "
        f"BC={stats['bc_mean']} | AO={stats['ao_mean']:.2f} R={stats['rough_mean']:.2f} M={stats['metal_mean']:.2f}"
    )
    return stats


def build_qa_sheet(specs: list[FinishSpec], out_path: Path) -> Path:
    tile = 256
    header_h = 26
    cols = 5
    col_titles = ["BaseColor (2K)", "2x2 Tiled", "50% Seam Roll", "NormalDX", "ORM (A/R/M)"]
    canvas_w = cols * tile
    canvas_h = 30 + len(specs) * (tile + header_h)
    canvas = Image.new("RGB", (canvas_w, canvas_h), (24, 26, 30))
    draw = ImageDraw.Draw(canvas)

    for c, title in enumerate(col_titles):
        draw.text((c * tile + 8, 8), title, fill=(230, 235, 245))

    for row_idx, spec in enumerate(specs):
        y0 = 30 + row_idx * (tile + header_h)
        sdir = STAGING_ROOT / spec.slug
        dest_dir = OUT_ROOT / spec.slug
        stem = f"T_FF_Cust_{spec.slug}"
        stats_p = sdir / "stats.json"
        stats = json.loads(stats_p.read_text()) if stats_p.is_file() else {}

        bc_p = dest_dir / f"{stem}_BaseColor.png"
        n_p = dest_dir / f"{stem}_NormalDX.png"
        orm_p = dest_dir / f"{stem}_ORM.png"
        seam_p = sdir / f"{stem}_seam_cal.png"

        label = (
            f"{spec.display_name} ({spec.slug}, {spec.size}px) | edge={stats.get('edge_diff_bc', '?')} | "
            f"R={stats.get('rough_mean', '?')} M={stats.get('metal_mean', '?')}"
        )
        draw.rectangle([0, y0, canvas_w, y0 + header_h], fill=(38, 42, 48))
        draw.text((8, y0 + 6), label, fill=(255, 224, 140))

        def _paste(p: Path, col: int) -> None:
            if p.is_file():
                with Image.open(p) as im:
                    canvas.paste(im.convert("RGB").resize((tile, tile), Image.Resampling.LANCZOS), (col * tile, y0 + header_h))

        _paste(bc_p, 0)
        if bc_p.is_file():
            with Image.open(bc_p) as im:
                half = tile // 2
                sm = im.convert("RGB").resize((half, half), Image.Resampling.LANCZOS)
                tiled = Image.new("RGB", (tile, tile))
                for dy in (0, half):
                    for dx in (0, half):
                        tiled.paste(sm, (dx, dy))
                canvas.paste(tiled, (1 * tile, y0 + header_h))
        _paste(seam_p, 2)
        _paste(n_p, 3)
        _paste(orm_p, 4)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, optimize=True)
    print(f"[QA] Saved contact sheet -> {out_path} ({canvas.size[0]}x{canvas.size[1]})")
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate 16 new 2048px Customizer finish PBR texture sets via Comfy Tatami.")
    ap.add_argument("--all", action="store_true", help="Process all 16 finishes")
    ap.add_argument("--category", choices=["woods", "stones", "metals"], help="Filter by category")
    ap.add_argument("--names", nargs="+", help="Specific finish slugs (e.g. Wood_Redwood)")
    ap.add_argument("--force", action="store_true", help="Force regeneration even if raw files exist")
    ap.add_argument("--seed-offset", type=int, default=0, help="Add offset to seeds for rerolls")
    ap.add_argument("--recalibrate-only", action="store_true", help="Skip ComfyUI; recalibrate & rebuild QA sheets")
    ap.add_argument("--auto-start", action="store_true", help="Start ComfyUI automatically if not running")
    ap.add_argument("--stop-if-started", action="store_true", help="Stop ComfyUI on exit if this script started it")
    args = ap.parse_args()

    if args.names:
        specs = [SPEC_BY_SLUG[n] for n in args.names]
    elif args.category:
        specs = [f for f in FINISHES if f.category == args.category]
    else:
        specs = list(FINISHES)

    if args.seed_offset:
        specs = [FinishSpec(**{**s.__dict__, "seed": s.seed + args.seed_offset}) for s in specs]

    started_comfy = False
    try:
        if not args.recalibrate_only:
            _, tmod = _load_tatami_modules()
            started_comfy = _ensure_comfy_running(tmod, auto_start=args.auto_start)
            for idx, spec in enumerate(specs, start=1):
                print(f"=== [{idx}/{len(specs)}] {spec.display_name} ({spec.slug}) ===")
                _run_spec(spec, force=args.force)
                calibrate_and_promote(spec)
        else:
            for spec in specs:
                calibrate_and_promote(spec)

        for cat in ("woods", "stones", "metals"):
            cat_specs = [f for f in FINISHES if f.category == cat and (OUT_ROOT / f.slug / f"T_FF_Cust_{f.slug}_BaseColor.png").is_file()]
            if cat_specs:
                build_qa_sheet(cat_specs, QA_ROOT / f"QA_{cat}.png")
        ready_all = [f for f in FINISHES if (OUT_ROOT / f.slug / f"T_FF_Cust_{f.slug}_BaseColor.png").is_file()]
        if ready_all:
            build_qa_sheet(ready_all, QA_ROOT / "QA_All_16_Finishes.png")
    finally:
        if started_comfy and args.stop_if_started:
            _stop_comfy()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
