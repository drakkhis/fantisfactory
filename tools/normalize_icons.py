#!/usr/bin/env python3
"""
Normalize & batch re-render FantisFactory build-menu and item icons to match
Vanilla Satisfactory / Satisfactory Plus slot sizing (~92% dominant-axis fill
with ~4% breathing margin and subtle optical upward bias above stack counts).

Modes (CLI):
  Normalize remaining small/unmatched icons + audit outside Blender:
    .venv/bin/python tools/normalize_icons.py --normalize-remaining --audit

  Batch re-render undersized/clipped .blend icons in headless Blender,
  normalize any remaining icons without single-.blend sources, and audit:
    /usr/bin/blender --background --python-exit-code 1 \\
      --python tools/normalize_icons.py -- --batch-blender --normalize-remaining --audit
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest.json"
BLENDER_ROOT = REPO_ROOT / "assets" / "blender"
MODELS_DIR = REPO_ROOT / "tools" / "models"


def measure_icon(path: Path, alpha_thresh: int = 12) -> tuple[float, float, float, float, bool, int, int]:
    """Measure opaque fill ratios, optical center Y, edge clipping, and dimensions."""
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        w, h = rgba.size
        alpha = np.asarray(rgba)[:, :, 3]

    ys, xs = np.where(alpha > alpha_thresh)
    if len(xs) == 0:
        return (0.0, 0.0, 0.0, 0.5, False, w, h)

    bw = int(xs.max() - xs.min() + 1)
    bh = int(ys.max() - ys.min() + 1)
    fill_w = bw / float(w)
    fill_h = bh / float(h)
    max_fill = max(fill_w, fill_h)
    cy = ((float(ys.min()) + float(ys.max()) + 1.0) * 0.5) / float(h)
    edge_clipped = bool(
        (alpha[0, :] > alpha_thresh).any()
        or (alpha[-1, :] > alpha_thresh).any()
        or (alpha[:, 0] > alpha_thresh).any()
        or (alpha[:, -1] > alpha_thresh).any()
    )
    return (max_fill, fill_w, fill_h, cy, edge_clipped, w, h)


def normalize_icon_pair(
    src_img_or_path: Path | Image.Image,
    out_512: Path,
    out_256: Path,
    target_fill: float = 0.92,
    optical_cy: float = 0.46,
    margin_ratio: float = 0.04,
    sharpen_on_upscale: bool = True,
) -> bool:
    """
    Crop to tight alpha bounds, premultiplied-LANCZOS scale to ~92% dominant fill,
    apply interior unsharp detail crispness on upscales, optically lift above badge,
    and save paired 512x512 and 256x256 RGBA PNGs.
    """
    if isinstance(src_img_or_path, Image.Image):
        src = src_img_or_path.convert("RGBA")
    else:
        with Image.open(src_img_or_path) as im:
            src = im.convert("RGBA")

    w, h = src.size
    arr = np.asarray(src, dtype=np.uint8)
    alpha_u8 = arr[:, :, 3]
    ys, xs = np.where(alpha_u8 > 8)
    if len(xs) == 0:
        print(f"[WARN] Empty alpha channel in source icon for {out_512.name}; skipping.", file=sys.stderr)
        return False

    tight_x0 = int(xs.min())
    tight_y0 = int(ys.min())
    tight_x1 = int(xs.max()) + 1
    tight_y1 = int(ys.max()) + 1
    tight_w = tight_x1 - tight_x0
    tight_h = tight_y1 - tight_y0

    crop_x0 = max(0, tight_x0 - 2)
    crop_y0 = max(0, tight_y0 - 2)
    crop_x1 = min(w, tight_x1 + 2)
    crop_y1 = min(h, tight_y1 + 2)
    crop_arr = arr[crop_y0:crop_y1, crop_x0:crop_x1].astype(np.float32)
    crop_h, crop_w = crop_arr.shape[:2]

    # Premultiply RGB by normalized alpha so LANCZOS never bleeds black border halos
    a_norm = crop_arr[:, :, 3:4] / 255.0
    premul_rgb = crop_arr[:, :, :3] * a_norm
    ch_r = Image.fromarray(premul_rgb[:, :, 0], mode="F")
    ch_g = Image.fromarray(premul_rgb[:, :, 1], mode="F")
    ch_b = Image.fromarray(premul_rgb[:, :, 2], mode="F")
    ch_a = Image.fromarray(crop_arr[:, :, 3], mode="F")

    pad_left = float(tight_x0 - crop_x0)
    pad_top = float(tight_y0 - crop_y0)

    out_512.parent.mkdir(parents=True, exist_ok=True)
    out_256.parent.mkdir(parents=True, exist_ok=True)

    for size_px, out_path in ((512, out_512), (256, out_256)):
        margin = round(size_px * margin_ratio)
        target_span = round(size_px * target_fill)
        scale = target_span / float(max(tight_w, tight_h))

        # Guard against padded bbox spilling past edge on extreme aspect icons
        new_w = max(1, round(crop_w * scale))
        new_h = max(1, round(crop_h * scale))
        if max(new_w, new_h) > size_px:
            scale = float(size_px) / float(max(crop_w, crop_h))
            new_w = max(1, round(crop_w * scale))
            new_h = max(1, round(crop_h * scale))

        r_res = np.asarray(ch_r.resize((new_w, new_h), Image.Resampling.LANCZOS), dtype=np.float32)
        g_res = np.asarray(ch_g.resize((new_w, new_h), Image.Resampling.LANCZOS), dtype=np.float32)
        b_res = np.asarray(ch_b.resize((new_w, new_h), Image.Resampling.LANCZOS), dtype=np.float32)
        a_res = np.clip(np.asarray(ch_a.resize((new_w, new_h), Image.Resampling.LANCZOS), dtype=np.float32), 0.0, 255.0)

        premul_res = np.stack([r_res, g_res, b_res], axis=2)
        mask = a_res > 0.5
        rgb_f = np.zeros((new_h, new_w, 3), dtype=np.float32)
        rgb_f[mask] = np.clip((premul_res[mask] * 255.0) / a_res[mask, None], 0.0, 255.0)
        rgb_u8 = np.clip(np.rint(rgb_f), 0, 255).astype(np.uint8)

        if sharpen_on_upscale and scale > 1.15:
            sharp_rgb = np.asarray(
                Image.fromarray(rgb_u8, mode="RGB").filter(
                    ImageFilter.UnsharpMask(radius=1.0, percent=35, threshold=2)
                ),
                dtype=np.float32,
            )
            # Restrict unsharp blend to solid interior pixels so silhouette alpha stays halo-free
            interior = np.clip((a_res - 96.0) / 159.0, 0.0, 1.0)[:, :, None]
            rgb_u8 = np.clip(np.rint(rgb_u8.astype(np.float32) * (1.0 - interior) + sharp_rgb * interior), 0, 255).astype(
                np.uint8
            )

        a_u8 = np.clip(np.rint(a_res), 0, 255).astype(np.uint8)
        resized_rgba = Image.fromarray(np.dstack([rgb_u8, a_u8]), mode="RGBA")

        new_tight_w = tight_w * scale
        new_tight_h = tight_h * scale
        placed_tight_x0 = round((size_px - new_tight_w) * 0.5)
        placed_tight_y0 = max(
            margin,
            min(size_px - margin - round(new_tight_h), round(size_px * optical_cy - new_tight_h * 0.5)),
        )
        paste_x = round(placed_tight_x0 - pad_left * scale)
        paste_y = round(placed_tight_y0 - pad_top * scale)

        canvas = Image.new("RGBA", (size_px, size_px), (0, 0, 0, 0))
        canvas.paste(resized_rgba, (paste_x, paste_y), resized_rgba)
        canvas.save(out_path, format="PNG")

    return True


def _load_manifest_icon_pairs() -> list[tuple[str, Path, Path]]:
    """Return sorted (base_512_name, path_512, path_256) pairs for all square manifest icons."""
    data = json.loads(MANIFEST_PATH.read_text())
    by_name = {entry["name"]: entry for entry in data.get("icons", [])}
    pairs: list[tuple[str, Path, Path]] = []
    for name, entry_512 in by_name.items():
        if not name.endswith("_512"):
            continue
        name_256 = f"{name[:-4]}_256"
        entry_256 = by_name.get(name_256)
        if entry_256 is None:
            continue
        pairs.append((name, REPO_ROOT / entry_512["file"], REPO_ROOT / entry_256["file"]))
    pairs.sort(key=lambda x: x[0])
    return pairs


def _build_icon_to_blend_map() -> dict[str, Path]:
    """Match _512 manifest icons to single-mesh source .blend files under assets/blender/."""
    blends = {b.stem.lower(): b for b in BLENDER_ROOT.rglob("*.blend")}
    script_map: dict[str, Path] = {}
    for py in sorted(MODELS_DIR.glob("*.py")):
        txt = py.read_text(errors="ignore")
        for m in re.finditer(r"([A-Za-z0-9_]+)\.blend.*?T_Icon_([A-Za-z0-9_]+)_512\.png", txt, re.S):
            if len(m.group(0)) < 400:
                bname = m.group(1).lower()
                iname = f"T_Icon_{m.group(2)}_512"
                if bname in blends and iname not in script_map:
                    script_map[iname] = blends[bname]

    out: dict[str, Path] = {}
    for name_512, _, _ in _load_manifest_icon_pairs():
        base = name_512.removeprefix("T_Icon_").removesuffix("_512").lower()
        bp = script_map.get(name_512)
        if bp is None:
            for cand in (f"sm_ff_{base}", base, f"icon_{base}", f"sm_{base}"):
                if cand in blends:
                    bp = blends[cand]
                    break
        if bp is not None:
            out[name_512] = bp
    return out


def run_batch_blender(
    min_fill_trigger: float = 0.72,
    render_size: int = 640,
    samples: int = 48,
    fill_ndc: float = 0.86,
) -> tuple[int, int]:
    """Re-render all undersized or edge-clipped .blend-backed icons in headless Blender."""
    import bpy  # type: ignore[import-not-found]

    sys.path.insert(0, str(REPO_ROOT / "tools"))
    import blender_ue_toolkit as toolkit  # noqa: E402

    pairs = _load_manifest_icon_pairs()
    blend_map = _build_icon_to_blend_map()

    targets: list[tuple[str, Path, Path, Path, float, bool]] = []
    for name_512, path_512, path_256 in pairs:
        if not path_512.exists() or name_512 not in blend_map:
            continue
        mf, _, _, _, clipped, _, _ = measure_icon(path_512)
        if mf < min_fill_trigger or clipped:
            targets.append((name_512, path_512, path_256, blend_map[name_512], mf, clipped))

    print(f"[batch-blender] {len(targets)} icon(s) queued for auto-framed Cycles re-render.")
    if not targets:
        return (0, 0)

    rendered_ok = 0
    fallback_count = 0
    t_start = time.monotonic()

    with tempfile.TemporaryDirectory(prefix="ff_icon_rerender_") as tmpdir_str:
        tmp_png = Path(tmpdir_str) / "raw_640.png"
        for idx, (name_512, path_512, path_256, blend_path, old_fill, was_clipped) in enumerate(targets, 1):
            bpy.ops.wm.open_mainfile(filepath=str(blend_path))
            scene = bpy.context.scene
            cam = bpy.data.objects.get("Studio_Icon_Camera") or scene.camera
            if cam is None or not toolkit.auto_frame_icon_camera(scene, cam, fill_ndc=fill_ndc):
                print(f"[WARN] {idx}/{len(targets)} {name_512}: camera/mesh auto-frame failed; deferring to PNG normalize.")
                fallback_count += 1
                continue

            scene.camera = cam
            toolkit.configure_fast_cycles_device(scene)
            scene.cycles.samples = samples
            scene.cycles.use_denoising = True
            scene.render.resolution_x = render_size
            scene.render.resolution_y = render_size
            scene.render.resolution_percentage = 100
            scene.render.film_transparent = True
            scene.render.image_settings.file_format = "PNG"
            scene.render.image_settings.color_mode = "RGBA"
            scene.render.filepath = str(tmp_png)

            if tmp_png.exists():
                tmp_png.unlink()

            try:
                bpy.ops.render.render(write_still=True)
            except Exception as exc:
                print(f"[WARN] GPU render failed on {name_512} ({exc}); retrying on CPU.")
                scene.cycles.device = "CPU"
                bpy.ops.render.render(write_still=True)

            if not tmp_png.exists():
                print(f"[WARN] {name_512}: render produced no output; deferring to PNG normalize.")
                fallback_count += 1
                continue

            with Image.open(tmp_png) as raw_im:
                raw_rgba = raw_im.convert("RGBA")
                raw_fill, _, _, _, raw_clipped, _, _ = measure_icon(tmp_png)
                if raw_fill < 0.15:
                    print(f"[WARN] {name_512}: raw render fill {raw_fill:.2f} too small; keeping existing PNG.")
                    fallback_count += 1
                    continue

                if normalize_icon_pair(raw_rgba, path_512, path_256):
                    new_fill, _, _, _, new_clipped, _, _ = measure_icon(path_512)
                    if 0.88 <= new_fill <= 0.95 and not new_clipped:
                        rendered_ok += 1
                        if idx % 20 == 0 or idx == len(targets) or was_clipped:
                            elapsed = time.monotonic() - t_start
                            print(
                                f"[{idx:3d}/{len(targets)}] {name_512}: "
                                f"{old_fill:.2f} (clip={was_clipped}) -> {new_fill:.2f} (raw={raw_fill:.2f}, clip={raw_clipped}) "
                                f"[{elapsed:.1f}s]"
                            )
                    else:
                        print(f"[WARN] {name_512}: post-normalize fill={new_fill:.2f} clip={new_clipped} out of band.")
                        fallback_count += 1
                else:
                    fallback_count += 1

    print(f"[batch-blender] Completed: {rendered_ok} re-rendered cleanly, {fallback_count} deferred/fallback.")
    return (rendered_ok, fallback_count)


def run_normalize_remaining(min_fill: float = 0.89, max_fill: float = 0.95) -> int:
    """Normalize any square icon pairs outside target fill/framing directly from their 512 PNG."""
    pairs = _load_manifest_icon_pairs()
    updated = 0
    for name_512, path_512, path_256 in pairs:
        if not path_512.exists():
            print(f"[ERROR] Missing PNG: {path_512}", file=sys.stderr)
            continue
        mf, _, _, cy, clipped, _, _ = measure_icon(path_512)
        needs_256 = not path_256.exists()
        needs_fill = mf < min_fill or mf > max_fill
        # Also lift short/wide icons whose opaque center still sits below 0.51
        needs_cy = mf >= min_fill and cy > 0.51 and (not clipped)
        if needs_fill or needs_256 or needs_cy:
            if normalize_icon_pair(path_512, path_512, path_256):
                updated += 1
    print(f"[normalize-remaining] Normalized {updated} icon pair(s).")
    return updated


def run_audit(qa_out: Path | None = None, min_fill: float = 0.89, max_fill: float = 0.95) -> int:
    """Audit all manifest square icons and build a simulated inventory-slot QA contact sheet."""
    pairs = _load_manifest_icon_pairs()
    bad: list[tuple[str, float, float, float, bool]] = []
    fills: list[float] = []
    for name_512, path_512, path_256 in pairs:
        for check_path, label in ((path_512, name_512), (path_256, f"{name_512[:-4]}_256")):
            if not check_path.exists():
                bad.append((label, 0.0, 0.0, 0.0, False))
                continue
            mf, fw, fh, cy, clipped, w, h = measure_icon(check_path)
            if label == name_512:
                fills.append(mf)
            if mf < min_fill or mf > max_fill or clipped or w != h:
                bad.append((label, mf, fw, fh, clipped))

    banner_path = REPO_ROOT / "assets/exports/tier02/icons/shop/T_Icon_Shop_GuildCrestBanner.png"
    with Image.open(banner_path) as bim:
        bw, bh = bim.size

    print(
        f"[audit] Square pairs={len(pairs)} ({len(pairs) * 2} PNGs): "
        f"min_fill={min(fills):.3f}, median={float(np.median(fills)):.3f}, max_fill={max(fills):.3f}, "
        f"violations={len(bad)}, banner_size={bw}x{bh}"
    )
    for row in bad[:20]:
        print(f"  VIOLATION: {row}")

    if qa_out is not None:
        _render_inventory_qa_grid(qa_out)

    return 1 if (bad or (bw, bh) != (512, 128)) else 0


def _render_inventory_qa_grid(qa_out: Path) -> None:
    """Composite a 4x4 grid of representative icons inside simulated Satisfactory inventory slots."""
    sample_names = [
        ("T_Icon_Paleberry_512", "5"),
        ("T_Icon_AnthraciteCoal_512", "200"),
        ("T_Icon_CrucibleSteelIngot_512", "100"),
        ("T_Icon_AetherWingHarness_512", "1"),
        ("T_Icon_WoodcuttersAxe_512", "1"),
        ("T_Icon_TimberPlanks_512", "500"),
        ("T_Icon_WroughtIronIngot_512", "200"),
        ("T_Icon_ConduitBraid_512", "100"),
        ("T_Icon_BrassIngot_512", "200"),
        ("T_Icon_SunGoldOre_512", "200"),
        ("T_Icon_BreathWardFilter_512", "50"),
        ("T_Icon_PulseNobelisk_512", "50"),
        ("T_Icon_Ladder_512", "74"),
        ("T_Icon_LeyLineExtractor_512", "1"),
        ("T_Icon_DistillationAlembic_512", "2"),
        ("T_Icon_PipeFloorHole_512", "12"),
    ]
    by_name = {n: p512 for n, p512, _ in _load_manifest_icon_pairs()}

    cell = 168
    pad = 12
    cols = 4
    rows = 4
    w_tot = cols * cell + (cols + 1) * pad
    h_tot = rows * cell + (rows + 1) * pad
    sheet = Image.new("RGBA", (w_tot, h_tot), (22, 24, 28, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 22)
    except Exception:
        font = ImageFont.load_default()

    for idx, (iname, qty) in enumerate(sample_names):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell + pad)
        y0 = pad + r * (cell + pad)
        # Simulated Satisfactory inventory slot background & border
        draw.rectangle((x0, y0, x0 + cell - 1, y0 + cell - 1), fill=(46, 48, 53, 255), outline=(92, 95, 102, 255), width=2)
        p = by_name.get(iname)
        if p and p.exists():
            with Image.open(p) as im:
                icon = im.convert("RGBA").resize((cell - 12, cell - 12), Image.Resampling.LANCZOS)
            sheet.paste(icon, (x0 + 6, y0 + 6), icon)

        # Simulated Satisfactory bottom-right orange quantity badge
        tw = max(32, len(qty) * 15 + 14)
        bx0 = x0 + cell - tw - 4
        by0 = y0 + cell - 34
        bx1 = x0 + cell - 4
        by1 = y0 + cell - 4
        draw.rectangle((bx0, by0, bx1, by1), fill=(224, 126, 38, 255))
        draw.text((bx0 + 7, by0 + 4), qty, fill=(255, 255, 255, 255), font=font)

    qa_out.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(qa_out, format="PNG")
    print(f"[audit] Saved inventory QA grid -> {qa_out}")


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description="FantisFactory icon normalization & Blender batch re-render.")
    parser.add_argument("--batch-blender", action="store_true", help="Re-render small/clipped icons inside Blender.")
    parser.add_argument("--normalize-remaining", action="store_true", help="Normalize remaining icons via Premul LANCZOS.")
    parser.add_argument("--audit", action="store_true", help="Verify fill ratios across all 313 square icon pairs.")
    parser.add_argument("--no-qa", action="store_true", help="Skip generating the /tmp/qa_icons_grid.png image during --audit.")
    parser.add_argument("--qa-out", type=Path, default=Path("/tmp/qa_icons_grid.png"), help="QA grid output path.")
    args = parser.parse_args(argv)

    if args.batch_blender:
        try:
            import bpy  # type: ignore[import-not-found]  # noqa: F401
        except ImportError:
            print("ERROR: --batch-blender must be run inside headless Blender.", file=sys.stderr)
            return 1
        run_batch_blender()

    if args.normalize_remaining:
        run_normalize_remaining()

    if args.audit:
        return run_audit(qa_out=None if args.no_qa else args.qa_out)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
