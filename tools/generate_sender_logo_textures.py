#!/usr/bin/env python3
"""
Process raw generated UI sender artwork into chroma-keyed RGBA PNG textures
for FantisFactory audio notification popups and render a visual QA contact sheet.
"""

from __future__ import annotations

import argparse
from collections import deque
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "ui_sender"
DEFAULT_QA_PATH = REPO_ROOT / "build" / "QA_UI_SenderLogos.png"

SPECS = [
    {
        "key": "crest",
        "out_name": "T_UI_MasterAldric_Logo.png",
        "size": (1024, 512),
        "fit_box": (940, 380),
        "pad_px": 4,
        "label": "Master Aldric Crest (1024x512)",
    },
    {
        "key": "scroll",
        "out_name": "T_UI_MasterAldric_Scroll.png",
        "size": (512, 512),
        "fit_box": (410, 410),
        "pad_px": 4,
        "label": "Master Aldric Scroll (512x512)",
    },
    {
        "key": "eldritch_logo",
        "out_name": "T_UI_Eldritch_Logo.png",
        "size": (1024, 512),
        "fit_box": (940, 380),
        "pad_px": 4,
        "label": "Eldritch Banner (1024x512)",
    },
    {
        "key": "eldritch_rune",
        "out_name": "T_UI_Eldritch_Rune.png",
        "size": (512, 512),
        "fit_box": (410, 410),
        "pad_px": 4,
        "label": "Eldritch Rune Seal (512x512)",
    },
]


def _sample_border_bg(arr: np.ndarray) -> np.ndarray:
    """Estimate background RGB from outer 4-pixel border."""
    border = np.concatenate(
        [
            arr[:4, :, :].reshape(-1, 3),
            arr[-4:, :, :].reshape(-1, 3),
            arr[:, :4, :].reshape(-1, 3),
            arr[:, -4:, :].reshape(-1, 3),
        ],
        axis=0,
    )
    return np.median(border, axis=0).astype(np.float32)


def _despeckle_small_components(alpha: np.ndarray, min_pixels: int = 24) -> np.ndarray:
    """Remove tiny disconnected alpha speckles (e.g. compression confetti)."""
    h, w = alpha.shape
    mask = alpha > 0
    visited = np.zeros((h, w), dtype=bool)
    keep = np.zeros((h, w), dtype=bool)

    for y in range(h):
        xs = np.flatnonzero(mask[y] & ~visited[y])
        for x in xs:
            comp: list[tuple[int, int]] = []
            q: deque[tuple[int, int]] = deque([(y, int(x))])
            visited[y, int(x)] = True
            while q:
                cy, cx = q.popleft()
                comp.append((cy, cx))
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        q.append((ny, nx))
            if len(comp) >= min_pixels:
                ys, xs_c = zip(*comp)
                keep[np.array(ys), np.array(xs_c)] = True

    out = alpha.copy()
    out[~keep] = 0
    return out


def remove_chroma_green(im: Image.Image) -> Image.Image:
    """Convert solid chroma-green (#00FF00) background into clean, un-haloed RGBA."""
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    bg = _sample_border_bg(rgb)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]

    rb_max = np.maximum(r, b)
    green_excess = g - rb_max

    # Ramp alpha cleanly across anti-aliased edge boundary while preserving internal artwork
    t0 = 14.0
    t1 = 115.0
    alpha_f = np.clip((t1 - green_excess) / (t1 - t0), 0.0, 1.0)
    alpha_f[green_excess <= t0] = 1.0
    alpha_f[green_excess >= t1] = 0.0

    # Flood-fill guaranteed background from outer borders as well, trimming tiny bright edge fringes
    h, w = alpha_f.shape
    edge_bg = (green_excess > 6.0) & (g > 110.0) & (alpha_f < 0.99)
    alpha_f[edge_bg & (green_excess > 72.0)] = 0.0

    # Recover foreground color by un-premultiplying against sampled chroma-green background
    fg = rgb.copy()
    fringe = (alpha_f > 0.0) & (alpha_f < 1.0)
    if np.any(fringe):
        a = np.maximum(alpha_f[fringe, None], 0.12)
        bg_contrib = (1.0 - alpha_f[fringe, None]) * bg[None, :]
        recovered = np.clip((rgb[fringe] - bg_contrib) / a, 0.0, 255.0)
        # Hard-despill green on recovered boundary pixels so zero neon-green tint lingers
        rec_rb_max = np.maximum(recovered[:, 0], recovered[:, 2])
        recovered[:, 1] = np.minimum(recovered[:, 1], rec_rb_max)
        fg[fringe] = recovered

    # Mildly despill any opaque pixels touching strong green fringe
    touching_bg = np.zeros((h, w), dtype=bool)
    trans = alpha_f == 0.0
    touching_bg[1:, :] |= trans[:-1, :]
    touching_bg[:-1, :] |= trans[1:, :]
    touching_bg[:, 1:] |= trans[:, :-1]
    touching_bg[:, :-1] |= trans[:, 1:]
    opaque_edge = touching_bg & (alpha_f > 0.0)
    fg_rb_max = np.maximum(fg[:, :, 0], fg[:, :, 2])
    excess_edge = opaque_edge & (fg[:, :, 1] > fg_rb_max)
    fg[:, :, 1][excess_edge] = fg_rb_max[excess_edge]

    alpha_u8 = np.clip(np.rint(alpha_f * 255.0), 0, 255).astype(np.uint8)
    alpha_u8 = _despeckle_small_components(alpha_u8, min_pixels=32)

    fg[alpha_u8 == 0] = 0.0
    rgba = np.dstack([np.clip(np.rint(fg), 0, 255).astype(np.uint8), alpha_u8])
    return Image.fromarray(rgba, mode="RGBA")


def fit_to_safe_canvas(
    rgba_im: Image.Image,
    target_size: tuple[int, int],
    fit_box: tuple[int, int],
    pad_px: int = 4,
) -> Image.Image:
    """Crop to non-transparent bounds, fit centered inside safe box, keep 4px empty border."""
    alpha = np.asarray(rgba_im)[:, :, 3]
    ys, xs = np.nonzero(alpha > 4)
    if len(xs) == 0 or len(ys) == 0:
        raise ValueError("Image became completely transparent after chroma keying.")

    cropped = rgba_im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))

    tw, th = target_size
    max_w = min(fit_box[0], tw - 2 * pad_px)
    max_h = min(fit_box[1], th - 2 * pad_px)
    scale = min(max_w / cropped.width, max_h / cropped.height)
    new_w = max(1, int(round(cropped.width * scale)))
    new_h = max(1, int(round(cropped.height * scale)))

    resized = cropped.resize((new_w, new_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    px = (tw - new_w) // 2
    py = (th - new_h) // 2
    canvas.alpha_composite(resized, (px, py))

    # Enforce strictly transparent outer border for TA_CLAMP safety
    out_arr = np.array(canvas)
    out_arr[:pad_px, :, :] = 0
    out_arr[-pad_px:, :, :] = 0
    out_arr[:, :pad_px, :] = 0
    out_arr[:, -pad_px:, :] = 0
    return Image.fromarray(out_arr, mode="RGBA")


def _make_checkerboard(w: int, h: int, cell: int = 16) -> Image.Image:
    ys, xs = np.indices((h, w))
    grid = ((xs // cell) + (ys // cell)) % 2
    c0 = np.array([56, 60, 68, 255], dtype=np.uint8)
    c1 = np.array([82, 87, 96, 255], dtype=np.uint8)
    arr = np.where(grid[:, :, None] == 0, c0, c1)
    return Image.fromarray(arr, mode="RGBA")


def render_qa_sheet(outputs: Iterable[tuple[dict, Image.Image]], qa_path: Path) -> None:
    """Render checkerboard, dark HUD, and simulated circular ADA popup QA contact sheet."""
    entries = list(outputs)
    row_h = 280
    pad = 24
    col_w = 340
    total_w = pad * 5 + col_w * 4
    total_h = pad * 2 + row_h * len(entries) + 32

    sheet = Image.new("RGBA", (total_w, total_h), (24, 27, 33, 255))
    draw = ImageDraw.Draw(sheet)

    for row_idx, (spec, im) in enumerate(entries):
        y0 = pad + row_idx * row_h + 24
        draw.text((pad, y0 - 20), spec["label"], fill=(235, 224, 195, 255))

        box_h = row_h - 42
        max_prev_w = col_w - 20
        max_prev_h = box_h - 20
        scale = min(max_prev_w / im.width, max_prev_h / im.height)
        pw = max(1, int(round(im.width * scale)))
        ph = max(1, int(round(im.height * scale)))
        prev = im.resize((pw, ph), Image.Resampling.LANCZOS)

        # Panel 1: Checkerboard
        x1 = pad
        cb = _make_checkerboard(col_w, box_h)
        cb.alpha_composite(prev, ((col_w - pw) // 2, (box_h - ph) // 2))
        sheet.alpha_composite(cb, (x1, y0))
        draw.text((x1 + 8, y0 + 6), "Alpha Checker", fill=(210, 215, 222, 255))

        # Panel 2: Dark HUD backdrop
        x2 = pad * 2 + col_w
        dark = Image.new("RGBA", (col_w, box_h), (26, 29, 36, 255))
        dark.alpha_composite(prev, ((col_w - pw) // 2, (box_h - ph) // 2))
        sheet.alpha_composite(dark, (x2, y0))
        draw.text((x2 + 8, y0 + 6), "Dark HUD (#1A1D24)", fill=(210, 215, 222, 255))

        # Panel 3: Simulated BPW_ADANotification circular white badge
        x3 = pad * 3 + col_w * 2
        badge_bg = Image.new("RGBA", (col_w, box_h), (30, 34, 42, 255))
        bdraw = ImageDraw.Draw(badge_bg)
        diam = box_h - 28
        cx, cy = col_w // 2, box_h // 2 + 6
        bdraw.ellipse((cx - diam // 2, cy - diam // 2, cx + diam // 2, cy + diam // 2), fill=(244, 246, 248, 255))
        badge_scale = (diam * 0.90) / im.width
        bpw = max(1, int(round(im.width * badge_scale)))
        bph = max(1, int(round(im.height * badge_scale)))
        bprev = im.resize((bpw, bph), Image.Resampling.LANCZOS)
        badge_bg.alpha_composite(bprev, (cx - bpw // 2, cy - bph // 2))
        sheet.alpha_composite(badge_bg, (x3, y0))
        draw.text((x3 + 8, y0 + 6), "Popup White Badge", fill=(210, 215, 222, 255))

        # Panel 4: Compact HUD notification mockup (96px circular popup scale)
        x4 = pad * 4 + col_w * 3
        hud = Image.new("RGBA", (col_w, box_h), (18, 20, 25, 255))
        hdraw = ImageDraw.Draw(hud)
        hd = 96
        hcx, hcy = col_w // 2, box_h // 2 + 6
        hdraw.rounded_rectangle((36, hcy - 54, col_w - 36, hcy + 54), radius=10, fill=(38, 42, 50, 255), outline=(140, 120, 82, 255), width=2)
        hdraw.ellipse((hcx - hd // 2, hcy - hd // 2, hcx + hd // 2, hcy + hd // 2), fill=(244, 246, 248, 255))
        hscale = (hd * 0.90) / im.width
        hpw = max(1, int(round(im.width * hscale)))
        hph = max(1, int(round(im.height * hscale)))
        hprev = im.resize((hpw, hph), Image.Resampling.LANCZOS)
        hud.alpha_composite(hprev, (hcx - hpw // 2, hcy - hph // 2))
        sheet.alpha_composite(hud, (x4, y0))
        draw.text((x4 + 8, y0 + 6), "HUD 96px Scale", fill=(210, 215, 222, 255))

    qa_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(qa_path)
    print(f"[QA] Saved {qa_path} ({sheet.width}x{sheet.height})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Post-process generated sender UI graphics into UE-ready RGBA PNGs.")
    parser.add_argument("--crest", required=True, help="Path to generated Master Aldric Guild Crest image")
    parser.add_argument("--scroll", required=True, help="Path to generated Master Aldric Scroll image")
    parser.add_argument("--eldritch-logo", required=True, help="Path to generated Eldritch Rune Banner image")
    parser.add_argument("--eldritch-rune", required=True, help="Path to generated Eldritch Rune Seal image")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--qa-out", default=str(DEFAULT_QA_PATH))
    args = parser.parse_args()

    inputs = {
        "crest": Path(args.crest),
        "scroll": Path(args.scroll),
        "eldritch_logo": Path(args.eldritch_logo),
        "eldritch_rune": Path(args.eldritch_rune),
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[tuple[dict, Image.Image]] = []

    for spec in SPECS:
        src = inputs[spec["key"]]
        if not src.is_file():
            raise FileNotFoundError(f"Missing input image for '{spec['key']}': {src}")
        with Image.open(src) as raw:
            rgba = remove_chroma_green(raw)
        final_im = fit_to_safe_canvas(rgba, spec["size"], spec["fit_box"], spec["pad_px"])
        out_path = out_dir / spec["out_name"]
        final_im.save(out_path, format="PNG")
        print(f"[OK] Wrote {out_path} ({final_im.width}x{final_im.height} RGBA)")
        rendered.append((spec, final_im))

    render_qa_sheet(rendered, Path(args.qa_out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
