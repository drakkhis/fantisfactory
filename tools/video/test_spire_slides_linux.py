#!/usr/bin/env python3
"""Linux UE5 Editor Slate self-test runner and QA contact-sheet stitcher for Spire slides."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

DEFAULT_AUDIT_DIR = Path("/tmp/ff_ue5_slide_audit")

SLIDE_LABELS = [
    "00: P1_0 Splash",
    "01: P1_1 ShipmentReady",
    "02: P1_2 Upcoming",
    "03: P1_3 NextObjective",
    "04: P2_0 Splash",
    "05: P2_1 ShipmentReady",
    "06: P2_2 Upcoming",
    "07: P2_3 NextObjective",
    "08: P3_0 Splash",
    "09: P3_1 ShipmentReady",
    "10: P3_2 Upcoming",
    "11: P3_3 NextObjective",
    "12: P3_4 Chronicles",
    "13: P4_0 Splash",
    "14: P4_1 ShipmentReady",
    "15: P4_2 Upcoming",
    "16: P4_3 NextObjective",
    "17: P4_4 Counsel",
    "18: P5_0 Splash",
    "19: P5_1 Marvel",
    "20: P5_2 Finale",
]

THUMB_IDS = [1, 5, 12, 14, 18]
ANIM_TIMES = [0.05, 0.45, 1.20, 2.20, 3.80, 6.00]


def run_ue_self_test(output_dir: Path, render_images: bool = True) -> None:
    import unreal  # type: ignore

    err = unreal.FFPresentationSlideWidget.run_spire_slides_editor_self_test(
        str(output_dir), bool(render_images)
    )
    if err:
        unreal.log_error(f"[SpireSlidesTest] FAILED:\n{err}")
        raise RuntimeError(f"Spire slides self-test failed:\n{err}")
    unreal.log(f"[SpireSlidesTest] Completed cleanly -> {output_dir}")


def _load_font(size: int):
    from PIL import ImageFont

    for candidate in (
        "/home/drakkhis/.local/share/fonts/windows/georgiab.ttf",
        "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def stitch_contact_sheets(audit_dir: Path) -> None:
    from PIL import Image, ImageDraw

    if not audit_dir.is_dir():
        raise FileNotFoundError(f"Audit output directory does not exist: {audit_dir}")

    font_title = _load_font(22)
    font_label = _load_font(16)

    # 1. All 21 Full View (1200x675 -> 480x270 tiles in 4x6 grid)
    cols = 4
    rows = 6
    tile_w, tile_h = 480, 270
    label_h = 28
    pad = 16
    hdr_h = 48
    grid_w = pad + cols * (tile_w + pad)
    grid_h = hdr_h + pad + rows * (tile_h + label_h + pad)
    grid = Image.new("RGB", (grid_w, grid_h), (28, 30, 35))
    draw = ImageDraw.Draw(grid)
    draw.text(
        (pad, 12),
        "UE5 Live Vulkan Slate Render — All 21 Spire Slides (1200x675 Full View)",
        fill=(242, 224, 178),
        font=font_title,
    )

    for slide_id in range(21):
        src_path = audit_dir / f"slide_{slide_id:02d}_full.png"
        if not src_path.exists():
            raise FileNotFoundError(f"Missing rendered slide frame: {src_path}")
        col = slide_id % cols
        row = slide_id // cols
        x0 = pad + col * (tile_w + pad)
        y0 = hdr_h + pad + row * (tile_h + label_h + pad)
        img = Image.open(src_path).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        grid.paste(img, (x0, y0))
        draw.rectangle([x0, y0 + tile_h, x0 + tile_w, y0 + tile_h + label_h], fill=(42, 45, 52))
        draw.text((x0 + 8, y0 + tile_h + 5), SLIDE_LABELS[slide_id], fill=(235, 228, 210), font=font_label)

    grid_out = audit_dir / "UE5_Render_All21_Grid.png"
    grid.save(grid_out)

    # 2. Slide 1 Animation Progression Strip (3x2 grid @ 480x270) + 5 HUD Thumbnails (1:1 320x180)
    anim_w, anim_h = 480, 270
    sheet_w = max(pad + 3 * (anim_w + pad), pad + len(THUMB_IDS) * (320 + pad))
    anim_rows = 2
    anim_section_h = hdr_h + anim_rows * (anim_h + label_h + pad)
    thumb_section_y = anim_section_h + 44
    sheet_h = thumb_section_y + 180 + label_h + pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (28, 30, 35))
    sdraw = ImageDraw.Draw(sheet)

    sdraw.text(
        (pad, 12),
        "UE5 Live Slate Animation Timeline — Slide 01 (Phase 1 Shipment Ready @ 1200x675)",
        fill=(242, 224, 178),
        font=font_title,
    )
    for idx, t_sec in enumerate(ANIM_TIMES):
        src_path = audit_dir / f"anim_s01_{idx}.png"
        if not src_path.exists():
            raise FileNotFoundError(f"Missing animation frame: {src_path}")
        col = idx % 3
        row = idx // 3
        x0 = pad + col * (anim_w + pad)
        y0 = hdr_h + row * (anim_h + label_h + pad)
        img = Image.open(src_path).convert("RGB").resize((anim_w, anim_h), Image.Resampling.LANCZOS)
        sheet.paste(img, (x0, y0))
        sdraw.rectangle([x0, y0 + anim_h, x0 + anim_w, y0 + anim_h + label_h], fill=(42, 45, 52))
        sdraw.text((x0 + 8, y0 + anim_h + 5), f"Frame {idx} | t = {t_sec:.2f}s", fill=(235, 228, 210), font=font_label)

    sdraw.text(
        (pad, anim_section_h + 10),
        "HUD Thumbnail ScaleToFit Renders (1:1 Native 320x180 Pixels)",
        fill=(242, 224, 178),
        font=font_title,
    )
    for idx, slide_id in enumerate(THUMB_IDS):
        src_path = audit_dir / f"thumb_slide_{slide_id:02d}.png"
        if not src_path.exists():
            raise FileNotFoundError(f"Missing thumbnail render: {src_path}")
        x0 = pad + idx * (320 + pad)
        y0 = thumb_section_y
        img = Image.open(src_path).convert("RGB")
        sheet.paste(img, (x0, y0))
        sdraw.rectangle([x0, y0 + 180, x0 + 320, y0 + 180 + label_h], fill=(42, 45, 52))
        sdraw.text((x0 + 8, y0 + 185), f"Thumb {SLIDE_LABELS[slide_id]}", fill=(235, 228, 210), font=font_label)

    strip_out = audit_dir / "UE5_Render_AnimStrip_And_Thumbs.png"
    sheet.save(strip_out)
    print(f"Stitched UE5 QA sheets: {grid_out} & {strip_out}")


def main() -> int:
    parser = argparse.ArgumentParser(description="UE5 Linux Spire Slides test & QA stitcher")
    parser.add_argument("--stitch", action="store_true", help="Stitch rendered PNGs into QA grids")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_AUDIT_DIR)
    parser.add_argument("--no-render", action="store_true")
    args = parser.parse_args()

    if args.stitch:
        stitch_contact_sheets(args.output_dir)
        return 0

    if "unreal" in sys.modules:
        run_ue_self_test(args.output_dir, render_images=not args.no_render)
        return 0

    try:
        import unreal  # type: ignore  # noqa: F401
    except ImportError:
        print("Pass --stitch for standalone QA stitching, or run under UnrealEditor-Cmd -ExecutePythonScript=...")
        return 1

    run_ue_self_test(args.output_dir, render_images=not args.no_render)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
