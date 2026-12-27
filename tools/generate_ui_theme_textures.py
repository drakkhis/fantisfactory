#!/usr/bin/env python3
"""
Generate high-DPI 9-slice textures and mechanical/arcane sprites for the
FantisFactory Magical Steampunk Wood UI/UX Overhaul.

Outputs:
  - assets/ui/theme/*.png
  - assets/packs/manifests/ue_import_manifest_ui_theme.json
  - /tmp/qa_ui_theme_sheet.png
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "assets" / "ui" / "theme"
MANIFEST_PATH = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest_ui_theme.json"
WOOD_TEX_PATH = REPO_ROOT / "assets" / "textures" / "ue_ready" / "brown_planks_03" / "T_brown_planks_03_BaseColor.png"
QA_SHEET_PATH = Path("/tmp/qa_ui_theme_sheet.png")

C_MAHOGANY = (0x2F, 0x1B, 0x12)
C_SIDEBAR  = (0x20, 0x12, 0x0B)
C_AGED_OAK = (0x3E, 0x26, 0x18)
C_VELLUM   = (0xE6, 0xD5, 0xB8)
C_BRASS    = (0xB5, 0x89, 0x38)
C_GOLD     = (0xE0, 0xB4, 0x58)
C_BRONZE_SEL = (0x8F, 0x62, 0x24)
C_AETHER   = (0x38, 0xE4, 0xFF)
C_EMBER    = (0xFF, 0x8C, 0x24)
C_CRIMSON  = (0xD9, 0x2B, 0x3A)
C_COPPER   = (0xB8, 0x6B, 0x3A)
C_DARK_RECESS = (0x12, 0x0B, 0x08)


def _load_wood_grain(size: tuple[int, int], tint_rgb: tuple[int, int, int], contrast: float = 1.0) -> Image.Image:
    w, h = size
    # Seam-free fine horizontal wood grain (zero plank gaps or vertical bands when 9-sliced)
    rng = np.random.default_rng(101)
    streak = rng.normal(0.0, 1.0, (h, max(4, w // 16))).astype(np.float32)
    streak_img = Image.fromarray(np.clip((streak * 0.12 + 0.5) * 255.0, 0, 255).astype(np.uint8), "L")
    streak_img = streak_img.resize((w, h), Image.Resampling.BICUBIC)
    grain_arr = np.asarray(streak_img, dtype=np.float32) / 255.0 - 0.5

    yy, xx = np.mgrid[0:h, 0:w]
    wave = 0.035 * np.sin(yy * 0.28 + np.sin(xx * 0.025) * 1.4) + 0.015 * np.sin(yy * 0.71)
    mod = np.clip(0.96 + (grain_arr * 0.14 + wave) * contrast, 0.80, 1.12).astype(np.float32)

    out = np.zeros((h, w, 4), dtype=np.uint8)
    for c in range(3):
        out[:, :, c] = np.clip(tint_rgb[c] * mod, 0, 255).astype(np.uint8)
    out[:, :, 3] = 255
    return Image.fromarray(out, "RGBA")


def _draw_rivet(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int = 3, highlight: tuple[int, int, int] = C_GOLD) -> None:
    draw.ellipse((cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1), fill=(22, 14, 9, 255))
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*C_BRASS, 255))
    draw.ellipse((cx - r + 1, cy - r + 1, cx, cy), fill=(*highlight, 255))


def _rounded_mask(size: tuple[int, int], radius: int, inset: int = 0) -> Image.Image:
    w, h = size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle((inset, inset, w - 1 - inset, h - 1 - inset), radius=radius, fill=255)
    return mask


def make_wood_panel(
    size: tuple[int, int],
    wood_rgb: tuple[int, int, int],
    border_rgb: tuple[int, int, int],
    accent_rgb: tuple[int, int, int],
    radius: int = 12,
    border_w: int = 5,
    rune_alpha: int = 0,
    joinery: bool = False,
) -> Image.Image:
    w, h = size
    base = _load_wood_grain(size, wood_rgb)

    # Alpha-composited inner bevel shadow (never overwrites RGB with unblended alpha)
    bevel = Image.new("RGBA", size, (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(bevel)
    for i in range(1, 9):
        a = int(110 * (1.0 - i / 9.0))
        bdraw.rounded_rectangle(
            (border_w + i, border_w + i, w - 1 - border_w - i, h - 1 - border_w - i),
            radius=max(2, radius - 3),
            outline=(10, 6, 4, a),
            width=1,
        )
    base = Image.alpha_composite(base, bevel)

    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle((1, 1, w - 2, h - 2), radius=radius, outline=(*border_rgb, 255), width=border_w)
    draw.rounded_rectangle((3, 3, w - 4, h - 4), radius=max(2, radius - 2), outline=(*C_GOLD, 255), width=1)
    draw.rounded_rectangle((border_w, border_w, w - 1 - border_w, h - 1 - border_w), radius=max(2, radius - 4), outline=(18, 10, 6, 255), width=2)

    off = border_w + 5
    for cx, cy in ((off, off), (w - 1 - off, off), (off, h - 1 - off), (w - 1 - off, h - 1 - off)):
        _draw_rivet(draw, cx, cy, r=3)

    base.putalpha(_rounded_mask(size, radius, inset=1))
    return base



def make_parchment_panel(size: tuple[int, int] = (256, 256)) -> Image.Image:
    w, h = size
    rng = np.random.default_rng(42)
    coarse = Image.fromarray(rng.integers(180, 255, (h // 8, w // 8), dtype=np.uint8), "L").resize((w, h), Image.Resampling.BICUBIC)
    fine = Image.fromarray(rng.integers(210, 255, (h // 2, w // 2), dtype=np.uint8), "L").resize((w, h), Image.Resampling.BILINEAR)
    noise = (np.asarray(coarse, dtype=np.float32) * 0.65 + np.asarray(fine, dtype=np.float32) * 0.35) / 255.0

    yy, xx = np.mgrid[0:h, 0:w]
    dx = (xx - w * 0.5) / (w * 0.5)
    dy = (yy - h * 0.5) / (h * 0.5)
    vignette = np.clip(1.0 - 0.16 * (dx * dx + dy * dy) ** 1.5, 0.76, 1.0)
    mod = np.clip(vignette * (0.88 + 0.16 * noise), 0.72, 1.03).astype(np.float32)

    arr = np.zeros((h, w, 4), dtype=np.uint8)
    for c in range(3):
        arr[:, :, c] = np.clip(C_VELLUM[c] * mod, 0, 255).astype(np.uint8)
    arr[:, :, 3] = 255
    img = Image.fromarray(arr, "RGBA")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle((3, 3, w - 4, h - 4), radius=8, outline=(120, 88, 52, 200), width=2)
    draw.rounded_rectangle((9, 9, w - 10, h - 10), radius=5, outline=(150, 114, 72, 110), width=1)
    for cx, cy in ((14, 14), (w - 15, 14), (14, h - 15), (w - 15, h - 15)):
        _draw_rivet(draw, cx, cy, r=4, highlight=C_GOLD)

    img.putalpha(_rounded_mask(size, radius=8, inset=1))
    return img


def make_brass_plaque(size: tuple[int, int] = (256, 64)) -> Image.Image:
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    sheen = 0.85 + 0.18 * np.sin((yy / max(1, h)) * math.pi) - 0.08 * np.abs(xx / max(1, w) - 0.5)
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    for c in range(3):
        arr[:, :, c] = np.clip(C_BRASS[c] * sheen, 0, 255).astype(np.uint8)
    arr[:, :, 3] = 255
    img = Image.fromarray(arr, "RGBA")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle((2, 2, w - 3, h - 3), radius=10, outline=(*C_GOLD, 240), width=2)
    draw.rounded_rectangle((7, 7, w - 8, h - 8), radius=6, fill=(38, 22, 14, 240), outline=(22, 12, 7, 255), width=2)
    for cx, cy in ((16, h // 2), (w - 17, h // 2)):
        _draw_rivet(draw, cx, cy, r=4)
    img.putalpha(_rounded_mask(size, radius=10, inset=1))
    return img


def make_slot_copper_felt(active: bool = False, size: tuple[int, int] = (128, 128)) -> Image.Image:
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle((4, 4, w - 5, h - 5), radius=12, fill=(24, 15, 11, 245))
    for i in range(1, 7):
        draw.rounded_rectangle((6 + i, 6 + i, w - 7 - i, h - 7 - i), radius=max(2, 10 - i), outline=(8, 4, 3, int(130 - i * 18)), width=1)

    rim = C_AETHER if active else C_COPPER
    draw.rounded_rectangle((3, 3, w - 4, h - 4), radius=12, outline=(*rim, 255), width=4)
    draw.rounded_rectangle((7, 7, w - 8, h - 8), radius=9, outline=(*(C_AETHER if active else C_GOLD), 160), width=1)

    if active:
        glow = Image.new("RGBA", size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.rounded_rectangle((4, 4, w - 5, h - 5), radius=12, outline=(*C_AETHER, 220), width=4)
        glow = glow.filter(ImageFilter.GaussianBlur(3.0))
        img = Image.alpha_composite(glow, img)
        draw = ImageDraw.Draw(img)
        for cx, cy in ((14, 14), (w - 15, 14), (14, h - 15), (w - 15, h - 15)):
            draw.polygon([(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)], fill=(*C_AETHER, 255))
    else:
        for cx, cy in ((12, 12), (w - 13, 12), (12, h - 13), (w - 13, h - 13)):
            _draw_rivet(draw, cx, cy, r=3)

    return img



def make_tube_frame(size: tuple[int, int] = (256, 48)) -> Image.Image:
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((14, 5, w - 15, h - 6), radius=(h - 12) // 2, fill=(14, 10, 8, 225), outline=(*C_BRASS, 255), width=3)
    draw.rounded_rectangle((22, 9, w - 23, 14), radius=2, fill=(235, 248, 255, 70))
    for x0, x1 in ((2, 18), (w - 19, w - 3)):
        draw.rounded_rectangle((x0, 2, x1, h - 3), radius=5, fill=(*C_BRASS, 255), outline=(*C_GOLD, 220), width=2)
        _draw_rivet(draw, (x0 + x1) // 2, h // 2, r=3)
    return img


def make_tube_fill(color_rgb: tuple[int, int, int], size: tuple[int, int] = (256, 40)) -> Image.Image:
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    v_norm = (yy / max(1, h - 1)) * 2.0 - 1.0
    cyl = np.clip(1.0 - 0.45 * (v_norm ** 2), 0.45, 1.0)
    sheen = np.exp(-((v_norm + 0.35) ** 2) * 18.0) * 0.55
    bubbles = np.clip(np.sin(xx * 0.19) * np.cos(yy * 0.41), 0.0, 1.0) * 0.16

    arr = np.zeros((h, w, 4), dtype=np.uint8)
    for c in range(3):
        arr[:, :, c] = np.clip(color_rgb[c] * cyl + 255.0 * (sheen + bubbles), 0, 255).astype(np.uint8)
    arr[:, :, 3] = 235
    img = Image.fromarray(arr, "RGBA")
    img.putalpha(_rounded_mask(size, radius=(h - 4) // 2, inset=2))
    return img


def make_slider_track(size: tuple[int, int] = (256, 32)) -> Image.Image:
    w, h = size
    img = _load_wood_grain(size, C_AGED_OAK)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((2, 4, w - 3, h - 5), radius=8, outline=(*C_BRASS, 255), width=3)
    draw.rectangle((14, h // 2 - 3, w - 15, h // 2 + 3), fill=(*C_DARK_RECESS, 255))
    for x in range(24, w - 20, 20):
        draw.line([(x, 7), (x, h - 8)], fill=(*C_GOLD, 180), width=2)
    img.putalpha(_rounded_mask(size, radius=8, inset=2))
    return img


def make_slider_lever(size: tuple[int, int] = (40, 56)) -> Image.Image:
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((4, 4, w - 5, h - 5), radius=8, fill=(*C_BRASS, 255), outline=(*C_GOLD, 255), width=2)
    draw.rounded_rectangle((9, 10, w - 10, h - 11), radius=4, fill=(*C_MAHOGANY, 255), outline=(20, 12, 8, 255), width=1)
    draw.ellipse((w // 2 - 5, h // 2 - 5, w // 2 + 5, h // 2 + 5), fill=(*C_AETHER, 230))
    return img


def make_gear(size: int = 128, teeth: int = 10, color_rgb: tuple[int, int, int] = C_BRASS) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx = cy = size / 2.0
    r_outer = size * 0.46
    r_root = size * 0.36
    r_inner = size * 0.16
    pts = []
    for i in range(teeth * 4):
        ang = (i / (teeth * 4)) * 2.0 * math.pi
        r = r_outer if (i % 4 in (1, 2)) else r_root
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=(*color_rgb, 255), outline=(*C_GOLD, 255))
    draw.ellipse((cx - r_root * 0.72, cy - r_root * 0.72, cx + r_root * 0.72, cy + r_root * 0.72), outline=(36, 22, 12, 210), width=3)
    for k in range(4):
        ang = k * math.pi * 0.5 + 0.35
        hx, hy = cx + r_root * 0.46 * math.cos(ang), cy + r_root * 0.46 * math.sin(ang)
        draw.ellipse((hx - size * 0.06, hy - size * 0.06, hx + size * 0.06, hy + size * 0.06), fill=(0, 0, 0, 0), outline=(*C_GOLD, 200), width=2)
    draw.ellipse((cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner), fill=(0, 0, 0, 0), outline=(*C_GOLD, 240), width=3)
    return img


def make_gauge_dial(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    c = size // 2
    draw.ellipse((4, 4, size - 5, size - 5), fill=(*C_VELLUM, 255), outline=(*C_BRASS, 255), width=14)
    draw.ellipse((14, 14, size - 15, size - 15), outline=(*C_GOLD, 220), width=2)
    for i in range(13):
        ang = math.radians(135 + i * (270 / 12))
        x0, y0 = c + (c - 30) * math.cos(ang), c + (c - 30) * math.sin(ang)
        x1, y1 = c + (c - 18) * math.cos(ang), c + (c - 18) * math.sin(ang)
        col = C_EMBER if i >= 9 else (0x23, 0x17, 0x0E)
        draw.line([(x0, y0), (x1, y1)], fill=(*col, 240), width=3 if i % 3 == 0 else 2)
    return img


def make_gauge_needle(size: int = 128) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    c = size // 2
    draw.polygon([(c - 5, c + 10), (c, 12), (c + 5, c + 10)], fill=(*C_EMBER, 255), outline=(*C_GOLD, 255))
    draw.ellipse((c - 10, c - 10, c + 10, c + 10), fill=(*C_BRASS, 255), outline=(*C_GOLD, 255), width=2)
    return img


def make_gauge_glass(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.arc((18, 18, size - 19, size - 19), start=200, end=330, fill=(230, 248, 255, 85), width=10)
    draw.ellipse((14, 14, size - 15, size - 15), outline=(210, 240, 255, 45), width=3)
    return img


def make_compass_astrolabe(size: int = 512) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    c = size // 2
    draw.ellipse((10, 10, size - 11, size - 11), outline=(*C_BRASS, 240), width=12)
    draw.ellipse((24, 24, size - 25, size - 25), outline=(*C_GOLD, 200), width=3)
    draw.ellipse((46, 46, size - 47, size - 47), outline=(*C_AETHER, 140), width=2)
    for deg in range(0, 360, 15):
        ang = math.radians(deg)
        r0 = c - 46
        r1 = c - (26 if deg % 45 == 0 else 34)
        col = C_AETHER if deg % 90 == 0 else C_GOLD
        draw.line(
            [(c + r0 * math.cos(ang), c + r0 * math.sin(ang)), (c + r1 * math.cos(ang), c + r1 * math.sin(ang))],
            fill=(*col, 230),
            width=4 if deg % 90 == 0 else 2,
        )
    return img


def make_radial_wheel(size: int = 512) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    c = size // 2
    draw.ellipse((14, 14, size - 15, size - 15), fill=(*C_MAHOGANY, 205), outline=(*C_BRASS, 255), width=16)
    draw.ellipse((170, 170, size - 171, size - 171), fill=(*C_DARK_RECESS, 215), outline=(*C_GOLD, 240), width=6)
    for k in range(8):
        ang = math.radians(k * 45)
        draw.line([(c + 86 * math.cos(ang), c + 86 * math.sin(ang)), (c + (c - 24) * math.cos(ang), c + (c - 24) * math.sin(ang))], fill=(*C_BRASS, 220), width=6)
    return img


def make_io_arrow(output: bool = False, size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    col = C_GOLD if output else C_COPPER
    draw.polygon([(12, 16), (48, 32), (12, 48), (22, 32)], fill=(*col, 255), outline=(*C_GOLD, 255))
    return img


def make_spire_backdrop(size: tuple[int, int] = (1024, 576)) -> Image.Image:
    w, h = size
    base = _load_wood_grain(size, C_MAHOGANY, contrast=1.15)
    # Recessed drafting console frame with antique brass trim & corner medallions
    bevel = Image.new("RGBA", size, (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(bevel)
    bdraw.rounded_rectangle((18, 18, w - 19, h - 19), radius=14, fill=(18, 10, 7, 130))
    bdraw.rounded_rectangle((36, 36, w - 37, h - 37), radius=10, outline=(*C_BRASS, 160), width=2)
    base = Image.alpha_composite(base, bevel)
    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle((4, 4, w - 5, h - 5), radius=16, outline=(*C_BRASS, 255), width=8)
    draw.rounded_rectangle((10, 10, w - 11, h - 11), radius=13, outline=(*C_GOLD, 220), width=2)
    for cx, cy in ((28, 28), (w - 29, 28), (28, h - 29), (w - 29, h - 29)):
        _draw_rivet(draw, cx, cy, r=6)
    base.putalpha(_rounded_mask(size, radius=16, inset=2))
    return base


def make_spire_phase_blueprint(phase_idx: int, size: int = 512) -> Image.Image:
    # Dark mahogany-vellum architectural plate with antique brass & gold ink Spire diagram
    img = make_wood_panel((size, size), (0x24, 0x15, 0x0E), C_BRASS, C_GOLD, radius=14, border_w=6)
    draw = ImageDraw.Draw(img)
    cx = size // 2
    base_y = size - 56

    # Subtle drafting compass circles behind the Spire
    for r in (96, 156, 206):
        draw.ellipse((cx - r, size // 2 - r, cx + r, size // 2 + r), outline=(*C_BRASS, 95), width=2)

    ink = (*C_GOLD, 235)
    glow = (*C_AETHER, 220) if phase_idx >= 3 else (*C_EMBER, 220)

    # Phase 1+: Stone & Timber Pedestal Foundation
    draw.polygon([(cx - 110, base_y), (cx + 110, base_y), (cx + 84, base_y - 44), (cx - 84, base_y - 44)], outline=ink, fill=(58, 36, 22, 220), width=3)
    draw.rectangle((cx - 56, base_y - 108, cx + 56, base_y - 44), outline=ink, fill=(48, 29, 18, 220), width=3)

    # Phase 2+: Masonry Spire Shaft & Buttress Arches
    if phase_idx >= 1:
        draw.polygon([(cx - 42, base_y - 108), (cx + 42, base_y - 108), (cx + 26, base_y - 230), (cx - 26, base_y - 230)], outline=ink, fill=(64, 42, 26, 220), width=3)
        draw.line([(cx - 76, base_y - 44), (cx - 32, base_y - 150)], fill=ink, width=3)
        draw.line([(cx + 76, base_y - 44), (cx + 32, base_y - 150)], fill=ink, width=3)

    # Phase 3+: Clockwork Gear Rings & Astrolabe
    if phase_idx >= 2:
        draw.polygon([(cx - 22, base_y - 230), (cx + 22, base_y - 230), (cx + 12, base_y - 315), (cx - 12, base_y - 315)], outline=ink, fill=(80, 56, 30, 220), width=3)
        draw.ellipse((cx - 74, base_y - 275, cx + 74, base_y - 175), outline=ink, width=4)
        draw.ellipse((cx - 54, base_y - 258, cx + 54, base_y - 192), outline=(*C_EMBER, 210), width=2)

    # Phase 4+: Constellation Halo & Floating Islands
    if phase_idx >= 3:
        draw.polygon([(cx - 10, base_y - 315), (cx + 10, base_y - 315), (cx, base_y - 388)], outline=glow, fill=(40, 88, 104, 200), width=3)
        draw.ellipse((cx - 118, base_y - 360, cx + 118, base_y - 280), outline=glow, width=3)
        for ix, iy in ((cx - 148, base_y - 220), (cx + 148, base_y - 245)):
            draw.polygon([(ix - 24, iy), (ix + 24, iy), (ix, iy + 26)], outline=ink, fill=(58, 38, 24, 230), width=2)

    # Phase 5: Celestial Ascension Crown & Beam
    if phase_idx >= 4:
        draw.line([(cx, base_y - 388), (cx, 28)], fill=glow, width=5)
        draw.ellipse((cx - 28, base_y - 416, cx + 28, base_y - 360), outline=glow, width=3)

    # Phase emblem pill at bottom
    draw.rounded_rectangle((cx - 72, base_y + 10, cx + 72, base_y + 38), radius=8, fill=(36, 21, 13, 240), outline=(*C_GOLD, 240), width=2)
    return img


def make_sub_header_bar(size: tuple[int, int] = (256, 44)) -> Image.Image:
    w, h = size
    img = _load_wood_grain(size, C_AGED_OAK, contrast=1.1)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((1, 1, w - 2, h - 2), radius=6, outline=(*C_BRASS, 255), width=2)
    draw.line([(6, h - 4), (w - 7, h - 4)], fill=(*C_GOLD, 210), width=2)
    img.putalpha(_rounded_mask(size, radius=6, inset=1))
    return img


def make_tab_plate(active: bool = False, size: tuple[int, int] = (192, 48)) -> Image.Image:
    w, h = size
    tint = C_BRONZE_SEL if active else C_SIDEBAR
    border = C_GOLD if active else C_BRASS
    img = _load_wood_grain(size, tint, contrast=1.1)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((1, 1, w - 2, h - 2), radius=8, outline=(*border, 255), width=3)
    if active:
        draw.line([(8, h - 4), (w - 9, h - 4)], fill=(*C_GOLD, 255), width=3)
    img.putalpha(_rounded_mask(size, radius=8, inset=1))
    return img


def make_warning_banner(size: tuple[int, int] = (384, 72)) -> Image.Image:
    w, h = size
    img = make_parchment_panel(size)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((2, 2, w - 3, h - 3), radius=8, outline=(*C_EMBER, 255), width=4)
    draw.rounded_rectangle((6, 6, w - 7, h - 7), radius=6, outline=(*C_BRASS, 240), width=2)
    # Amber wax seal emblem on left
    _draw_rivet(draw, 28, h // 2, r=10, highlight=C_EMBER)
    return img


def make_keep_courier_crest(size: tuple[int, int] = (256, 256)) -> Image.Image:
    img = make_wood_panel(size, C_SIDEBAR, C_BRASS, C_GOLD, radius=18, border_w=6)
    draw = ImageDraw.Draw(img)
    cx = cy = size[0] // 2
    draw.ellipse((cx - 76, cy - 76, cx + 76, cy + 76), outline=(*C_GOLD, 230), width=4)
    draw.ellipse((cx - 58, cy - 58, cx + 58, cy + 58), outline=(*C_BRASS, 190), width=2)
    # Stylized Guild courier shield & wings
    draw.polygon([(cx, cy - 42), (cx + 34, cy - 18), (cx + 26, cy + 28), (cx, cy + 46), (cx - 26, cy + 28), (cx - 34, cy - 18)], fill=(*C_AGED_OAK, 245), outline=(*C_GOLD, 255), width=3)
    draw.polygon([(cx, cy - 22), (cx + 14, cy), (cx, cy + 22), (cx - 14, cy)], fill=(*C_AETHER, 230))
    return img


def make_grid_aether_notice(size: tuple[int, int] = (256, 128)) -> Image.Image:
    img = make_wood_panel(size, C_SIDEBAR, C_BRASS, C_AETHER, radius=12, border_w=5)
    draw = ImageDraw.Draw(img)
    w, h = size
    draw.rounded_rectangle((12, 12, w - 13, h - 13), radius=8, outline=(*C_AETHER, 140), width=2)
    return img


def make_cover_brass_hatch(size: tuple[int, int] = (384, 160)) -> Image.Image:
    w, h = size
    img = make_wood_panel(size, C_MAHOGANY, C_BRASS, C_GOLD, radius=12, border_w=6)
    draw = ImageDraw.Draw(img)
    # Recessed inner brass frame + diagonal brass corner straps
    draw.rounded_rectangle((14, 14, w - 15, h - 15), radius=8, outline=(*C_BRASS, 210), width=2)
    for x0, y0, x1, y1 in (
        (14, 14, 42, 42),
        (w - 15, 14, w - 43, 42),
        (14, h - 15, 42, h - 43),
        (w - 15, h - 15, w - 43, h - 43),
    ):
        draw.line([(x0, y0), (x1, y1)], fill=(*C_BRASS, 230), width=3)
        _draw_rivet(draw, (x0 + x1) // 2, (y0 + y1) // 2, r=3)
    return img


def _load_ttf_font(px: int, serif: bool = True) -> ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if serif
        else [
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
        ]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, px)
            except Exception:
                pass
    return ImageFont.load_default()


def make_launch_console_bg(size: tuple[int, int] = (1546, 1024)) -> Image.Image:
    """1546x1024 1:1 mahogany & hammered brass console deck matching BPW_ProjectAssemblyLaunch slots."""
    w, h = size
    sx, sy = w / 1546.0, h / 1024.0

    def X(v: float) -> int:
        return int(round(v * sx))

    def Y(v: float) -> int:
        return int(round(v * sy))

    def R(v: float) -> int:
        return max(1, int(round(v * min(sx, sy))))

    base = _load_wood_grain(size, C_MAHOGANY, contrast=1.18)

    # Outer deck recessed shadow & upper/lower deck separation
    overlay = Image.new("RGBA", size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle((X(16), Y(16), w - X(17), h - Y(17)), radius=R(24), fill=(18, 10, 7, 110))
    # Upper wall behind monitor bezel (Y=0..412)
    od.rectangle((X(16), Y(16), w - X(17), Y(412)), fill=(22, 13, 9, 175))
    # Lower indicator bar background strip
    od.rectangle((X(16), Y(902), w - X(17), h - Y(17)), fill=(*C_SIDEBAR, 228))
    base = Image.alpha_composite(base, overlay)

    draw = ImageDraw.Draw(base)
    # Outer hammered brass casing
    draw.rounded_rectangle((X(4), Y(4), w - X(5), h - Y(5)), radius=R(26), outline=(*C_BRASS, 255), width=max(3, R(11)))
    draw.rounded_rectangle((X(14), Y(14), w - X(15), h - Y(15)), radius=R(20), outline=(*C_GOLD, 240), width=max(2, R(3)))
    # Horizontal brass molding separating upper monitor deck from lower control deck
    draw.line([(X(20), Y(412)), (w - X(21), Y(412))], fill=(*C_BRASS, 245), width=max(2, R(6)))
    draw.line([(X(20), Y(409)), (w - X(21), Y(409))], fill=(*C_GOLD, 210), width=max(1, R(2)))
    draw.line([(X(20), Y(900)), (w - X(21), Y(900))], fill=(*C_BRASS, 235), width=max(2, R(4)))

    # Ornate brass panel helper
    def draw_bay(x0: float, y0: float, x1: float, y1: float, fill_col: tuple[int, int, int, int], rim_col=C_BRASS, rim_w: int = 4) -> None:
        bx0, by0, bx1, by1 = X(x0), Y(y0), X(x1), Y(y1)
        draw.rounded_rectangle((bx0, by0, bx1, by1), radius=R(14), fill=fill_col, outline=(*rim_col, 245), width=max(2, R(rim_w)))
        draw.rounded_rectangle((bx0 + R(6), by0 + R(6), bx1 - R(6), by1 - R(6)), radius=R(10), outline=(*C_GOLD, 115), width=max(1, R(2)))
        for rx, ry in ((bx0 + R(15), by0 + R(15)), (bx1 - R(15), by0 + R(15)), (bx0 + R(15), by1 - R(15)), (bx1 - R(15), by1 - R(15))):
            _draw_rivet(draw, rx, ry, r=R(4))

    # 1. Left Ley-Line Stabilizers Bay (X=72..292, Y=418..846)
    draw_bay(72, 418, 292, 846, (20, 12, 8, 225), C_BRASS, 4)
    # Inset brushed walnut plate inside stabilizer bay
    draw.rounded_rectangle((X(84), Y(432), X(280), Y(758)), radius=R(10), fill=(36, 22, 15, 235), outline=(*C_GOLD, 165), width=max(1, R(2)))
    # Twin dark vertical slider slots aligned to mThrusterL (center 135.5) & mThrusterR (center 238.5)
    for sx0, sx1 in ((122, 149), (225, 252)):
        draw.rounded_rectangle((X(sx0), Y(464), X(sx1), Y(754)), radius=R(7), fill=(8, 5, 4, 255), outline=(*C_BRASS, 245), width=max(2, R(3)))
        draw.line([(X((sx0 + sx1) * 0.5), Y(470)), (X((sx0 + sx1) * 0.5), Y(748))], fill=(46, 30, 18, 190), width=max(1, R(2)))
    # Center graduated scale (10 down to 0) + major/minor brass ticks
    scale_font = _load_ttf_font(R(18), serif=True)
    num_col = (245, 224, 172, 255)
    for k in range(11):
        val = 10 - k
        yc = 472.0 + k * 27.0
        yy = Y(yc)
        # Inner major tick marks flanking center column X=187
        draw.line([(X(154), yy), (X(171), yy)], fill=(*C_GOLD, 245), width=max(2, R(2)))
        draw.line([(X(203), yy), (X(220), yy)], fill=(*C_GOLD, 245), width=max(2, R(2)))
        # Subtle outer ticks flanking slots
        draw.line([(X(102), yy), (X(116), yy)], fill=(*C_BRASS, 195), width=max(1, R(2)))
        draw.line([(X(258), yy), (X(272), yy)], fill=(*C_BRASS, 195), width=max(1, R(2)))
        draw.text((X(187), yy), str(val), fill=num_col, font=scale_font, anchor="mm")
        if k < 10:
            ym = Y(yc + 13.5)
            draw.line([(X(159), ym), (X(169), ym)], fill=(*C_BRASS, 170), width=1)
            draw.line([(X(205), ym), (X(215), ym)], fill=(*C_BRASS, 170), width=1)

    # 2. Ward Seals Bay (X=300..514, Y=418..846) + 6 brass bezel beds under A0..C1
    draw_bay(300, 418, 514, 846, (20, 12, 8, 220), C_BRASS, 4)
    for tx in (315, 414):
        for ty in (476, 576, 676):
            draw.rounded_rectangle(
                (X(tx - 6), Y(ty - 6), X(tx + 82), Y(ty + 65)),
                radius=R(8),
                fill=(14, 9, 6, 225),
                outline=(*C_BRASS, 185),
                width=max(1, R(2)),
            )

    # 3. Center ASCEND Lever Bay (X=524..1024, Y=372..888) - strictly below monitor bezel (Y>=372)
    draw_bay(524, 372, 1024, 888, (36, 22, 14, 240), C_GOLD, 5)
    # Flanking gilded diamond rune warning pillars
    for px0, px1 in ((532, 576), (972, 1016)):
        draw.rounded_rectangle((X(px0), Y(384), X(px1), Y(876)), radius=R(6), fill=(*C_AGED_OAK, 240), outline=(*C_GOLD, 225), width=max(1, R(2)))
        cx_p = X((px0 + px1) * 0.5)
        for dy_p in range(412, 860, 46):
            yy_p = Y(dy_p)
            draw.polygon(
                [(cx_p, yy_p - R(10)), (cx_p + R(9), yy_p), (cx_p, yy_p + R(10)), (cx_p - R(9), yy_p)],
                fill=(*C_EMBER, 215),
                outline=(*C_GOLD, 255),
            )
    # Deep crimson-brown/bronze recessed chute (584..964, 384..876)
    draw.rounded_rectangle((X(584), Y(384), X(964), Y(876)), radius=R(10), fill=(52, 31, 20, 245), outline=(*C_GOLD, 210), width=max(2, R(3)))
    draw.rounded_rectangle((X(596), Y(396), X(952), Y(864)), radius=R(8), fill=(38, 20, 14, 245), outline=(*C_BRASS, 150), width=1)
    # Twin vertical brass lever guide tracks
    for rail_x in (636, 912):
        draw.rounded_rectangle((X(rail_x - 10), Y(408), X(rail_x + 10), Y(852)), radius=R(6), fill=(12, 7, 5, 255), outline=(*C_BRASS, 220), width=max(1, R(2)))
        draw.line([(X(rail_x), Y(416)), (X(rail_x), Y(844))], fill=(*C_GOLD, 120), width=max(1, R(2)))
    # Subtle engraved brass medallion ring behind ASCEND (Y=610)
    draw.ellipse((X(774 - 84), Y(610 - 84), X(774 + 84), Y(610 + 84)), outline=(*C_BRASS, 140), width=max(2, R(3)))
    draw.ellipse((X(774 - 72), Y(610 - 72), X(774 + 72), Y(610 + 72)), outline=(*C_GOLD, 95), width=1)
    # Prominent engraved downward golden chevron arrow (Y=670..836, center X=774)
    shaft_pts = [
        (X(746), Y(670)), (X(802), Y(670)),
        (X(802), Y(754)), (X(846), Y(754)),
        (X(774), Y(836)),
        (X(702), Y(754)), (X(746), Y(754)),
    ]
    draw.polygon(shaft_pts, fill=(*C_BRASS, 130), outline=(*C_GOLD, 245))
    inner_pts = [
        (X(756), Y(682)), (X(792), Y(682)),
        (X(792), Y(764)), (X(824), Y(764)),
        (X(774), Y(820)),
        (X(724), Y(764)), (X(756), Y(764)),
    ]
    draw.polygon(inner_pts, fill=(*C_GOLD, 95), outline=(*C_GOLD, 180))

    # 4. Upper Right Aether Flow Attunement Astrolabe Dial Bay (X=1034..1288, Y=418..680)
    draw_bay(1034, 418, 1288, 680, (20, 12, 8, 225), C_BRASS, 4)
    ax, ay = X(1161.0), Y(576.0)  # Exact center of mKnob (1081+80, 496+80)
    for r_ring, cw, col, al in ((94, 4, C_BRASS, 220), (85, 2, C_GOLD, 235)):
        rr = R(r_ring)
        draw.ellipse((ax - rr, ay - rr, ax + rr, ay + rr), fill=(15, 9, 6, 220) if r_ring == 94 else None, outline=(*col, al), width=max(1, R(cw)))
    # Radial brass graduation ticks (every 15 deg across upper arc)
    for deg in range(-135, 136, 15):
        rad = math.radians(deg - 90.0)
        r0 = R(82)
        r1 = R(92 if deg % 45 == 0 else 88)
        draw.line(
            [(ax + r0 * math.cos(rad), ay + r0 * math.sin(rad)), (ax + r1 * math.cos(rad), ay + r1 * math.sin(rad))],
            fill=(*C_GOLD, 230 if deg % 45 == 0 else 150),
            width=max(2, R(3 if deg % 45 == 0 else 1)),
        )
    # 7 golden diamond markers at +/-135, +/-90, +/-45, 0 and crisp outer numerals 1..7
    dial_font = _load_ttf_font(R(21), serif=True)
    marker_degs = (-135.0, -90.0, -45.0, 0.0, 45.0, 90.0, 135.0)
    num_degs = (-124.0, -90.0, -45.0, 0.0, 45.0, 90.0, 124.0)
    for idx, (m_deg, n_deg) in enumerate(zip(marker_degs, num_degs), start=1):
        m_rad = math.radians(m_deg - 90.0)
        mx = ax + R(90) * math.cos(m_rad)
        my = ay + R(90) * math.sin(m_rad)
        dr_sz = R(5)
        draw.polygon([(mx, my - dr_sz), (mx + dr_sz, my), (mx, my + dr_sz), (mx - dr_sz, my)], fill=(*C_EMBER, 235), outline=(*C_GOLD, 255))
        n_rad = math.radians(n_deg - 90.0)
        nx = ax + R(107) * math.cos(n_rad)
        ny = ay + R(107) * math.sin(n_rad)
        draw.text((nx, ny), str(idx), fill=num_col, font=dial_font, anchor="mm")

    # 5. Lower Right Harmonic Conduits Bay (X=1034..1288, Y=690..846)
    draw_bay(1034, 690, 1288, 846, (20, 12, 8, 220), C_BRASS, 4)

    # 6. Far Right Ritual Buttons Bay (X=1296..1474, Y=418..846)
    draw_bay(1296, 418, 1474, 846, (20, 12, 8, 220), C_BRASS, 4)

    # 7. Top Scrying Monitor Bezel (X=480..1068, Y=36..360) with solid deep obsidian interior
    draw.rounded_rectangle((X(480), Y(36), X(1068), Y(360)), radius=R(16), fill=(*C_AGED_OAK, 255), outline=(*C_GOLD, 255), width=max(3, R(6)))
    draw.rounded_rectangle((X(488), Y(44), X(1060), Y(352)), radius=R(12), outline=(*C_BRASS, 220), width=max(2, R(3)))
    draw.rounded_rectangle((X(496), Y(54), X(1052), Y(346)), radius=R(9), fill=(11, 8, 7, 255), outline=(*C_BRASS, 235), width=max(2, R(3)))
    # Corner rivets on monitor frame
    for rx, ry in ((X(490), Y(46)), (X(1058), Y(46)), (X(490), Y(350)), (X(1058), Y(350))):
        _draw_rivet(draw, rx, ry, r=R(5))

    # 8. Bottom Indicator Bar (X=340..1208, Y=910..1012)
    draw_bay(340, 910, 1208, 1012, (24, 15, 10, 235), C_BRASS, 4)

    # Header/footer brass rivets (kept outside X=460..1088 top monitor bezel!)
    for k in range(1, 16):
        rx = int(w * k / 16.0)
        if rx < X(465) or rx > X(1082):
            _draw_rivet(draw, rx, Y(24), r=R(5))
        _draw_rivet(draw, rx, Y(995), r=R(5))

    base.putalpha(_rounded_mask(size, radius=24, inset=2))
    return base


def make_launch_slider_handle(size: tuple[int, int] = (96, 40)) -> Image.Image:
    """96x40 horizontal cylindrical dark-walnut & burnished-brass fader thumb with bright gold center line."""
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    yy = np.mgrid[0:h, 0:w][0]
    yn = (yy / max(1, h - 1)) * 2.0 - 1.0
    cyl = np.clip(0.50 + 0.52 * np.cos(yn * 1.30) + 0.28 * np.exp(-((yn + 0.22) ** 2) * 16.0), 0.22, 1.35)
    for c in range(3):
        arr[:, :, c] = np.clip(C_AGED_OAK[c] * cyl, 0, 255).astype(np.uint8)
    arr[:, :, 3] = 255
    bar = Image.fromarray(arr, "RGBA")
    bar.putalpha(_rounded_mask(size, radius=10, inset=2))
    img = Image.alpha_composite(img, bar)
    draw = ImageDraw.Draw(img)

    # Outer hammered brass casing
    draw.rounded_rectangle((2, 2, w - 3, h - 3), radius=10, outline=(*C_GOLD, 255), width=3)
    draw.rounded_rectangle((5, 5, w - 6, h - 6), radius=7, outline=(*C_BRASS, 220), width=1)

    # Ribbed grip ridges on left and right walnut shoulders
    for rx in range(12, 30, 5):
        draw.line([(rx, 7), (rx, h - 8)], fill=(*C_BRASS, 180), width=2)
        draw.line([(w - 1 - rx, 7), (w - 1 - rx, h - 8)], fill=(*C_BRASS, 180), width=2)

    # Center burnished brass saddle & luminous gold pointer indicator line
    cx, cy = w // 2, h // 2
    draw.rounded_rectangle((cx - 14, 4, cx + 14, h - 5), radius=5, fill=(*C_BRASS, 240), outline=(*C_GOLD, 255), width=2)
    draw.line([(8, cy), (w - 9, cy)], fill=(255, 232, 160, 255), width=3)
    draw.line([(cx - 10, cy), (cx + 10, cy)], fill=(255, 248, 214, 255), width=4)
    return img


def make_launch_astrolabe_knob(size: int = 512) -> Image.Image:
    """512x512 antique brass & obsidian astrolabe wheel with straight-up pointer arrow."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    c = size // 2

    # Outer notched brass bezel rim
    draw.ellipse((14, 14, size - 15, size - 15), fill=(36, 21, 13, 255), outline=(*C_BRASS, 255), width=20)
    draw.ellipse((32, 32, size - 33, size - 33), outline=(*C_GOLD, 235), width=4)
    draw.ellipse((68, 68, size - 69, size - 69), fill=(26, 15, 10, 255), outline=(*C_BRASS, 210), width=5)

    for k in range(24):
        ang = math.radians(k * 15.0)
        r0 = c - 36
        r1 = c - (14 if k % 2 == 0 else 22)
        draw.line(
            [(c + r0 * math.cos(ang), c + r0 * math.sin(ang)), (c + r1 * math.cos(ang), c + r1 * math.sin(ang))],
            fill=(*C_GOLD, 230),
            width=5 if k % 4 == 0 else 3,
        )

    # Inner crossed astrolabe filigree bars + center jewel
    for k in range(6):
        ang = math.radians(k * 60.0)
        draw.line(
            [(c + 44 * math.cos(ang), c + 44 * math.sin(ang)), (c + 174 * math.cos(ang), c + 174 * math.sin(ang))],
            fill=(*C_BRASS, 185),
            width=7,
        )
    draw.ellipse((c - 54, c - 54, c + 54, c + 54), fill=(*C_BRASS, 255), outline=(*C_GOLD, 255), width=5)
    draw.ellipse((c - 26, c - 26, c + 26, c + 26), fill=(*C_EMBER, 240), outline=(*C_GOLD, 255), width=3)

    # Prominent upward (12 o'clock) directional pointer needle matching TXUI_PA_Launch_Knob angle=0
    draw.polygon(
        [(c - 15, c - 46), (c, 42), (c + 15, c - 46)],
        fill=(*C_GOLD, 255),
        outline=(24, 14, 8, 255),
    )
    draw.ellipse((c - 10, 56, c + 10, 76), fill=(*C_AETHER, 255), outline=(*C_GOLD, 255), width=2)
    return img


def make_launch_ascension_lever(size: tuple[int, int] = (512, 128)) -> Image.Image:
    """512x128 horizontal hammered-brass cylindrical Ascension Lever grip handle."""
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Cylindrical vertical-lit shading across horizontal grip
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    yy = np.mgrid[0:h, 0:w][0]
    yn = (yy / max(1, h - 1)) * 2.0 - 1.0
    cyl = np.clip(0.55 + 0.50 * np.cos(yn * 1.25) + 0.35 * np.exp(-((yn + 0.25) ** 2) * 14.0), 0.25, 1.35)
    for c in range(3):
        arr[:, :, c] = np.clip(C_BRASS[c] * cyl, 0, 255).astype(np.uint8)
    arr[:, :, 3] = 255
    bar = Image.fromarray(arr, "RGBA")
    bar.putalpha(_rounded_mask(size, radius=24, inset=6))
    img = Image.alpha_composite(img, bar)
    draw = ImageDraw.Draw(img)

    # Mahogany grip ends & gilded center medallion
    for gx0, gx1 in ((28, 118), (w - 118, w - 28)):
        draw.rounded_rectangle((gx0, 14, gx1, h - 15), radius=14, fill=(*C_MAHOGANY, 240), outline=(*C_GOLD, 255), width=4)
        for rx in range(gx0 + 18, gx1 - 12, 24):
            draw.line([(rx, 18), (rx, h - 19)], fill=(*C_BRASS, 180), width=3)

    cx, cy = w // 2, h // 2
    draw.rounded_rectangle((132, 10, w - 132, h - 11), radius=18, outline=(*C_GOLD, 255), width=4)
    draw.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=(*C_SIDEBAR, 255), outline=(*C_GOLD, 255), width=5)
    draw.polygon([(cx, cy - 22), (cx + 22, cy), (cx, cy + 22), (cx - 22, cy)], fill=(*C_EMBER, 255), outline=(*C_GOLD, 255))
    return img


def make_launch_ritual_button(active: bool = False, size: tuple[int, int] = (256, 256)) -> Image.Image:
    """256x256 warm amber-gold illuminated Guild ritual button plaque."""
    w, h = size
    base_col = (242, 188, 72) if active else (208, 152, 54)
    rim_col = C_GOLD if active else C_BRASS
    yy, xx = np.mgrid[0:h, 0:w]
    dx = (xx - w * 0.5) / (w * 0.5)
    dy = (yy - h * 0.5) / (h * 0.5)
    rad = np.clip(1.12 - 0.34 * (dx * dx + dy * dy), 0.62, 1.15)

    arr = np.zeros((h, w, 4), dtype=np.uint8)
    for c in range(3):
        arr[:, :, c] = np.clip(base_col[c] * rad, 0, 255).astype(np.uint8)
    arr[:, :, 3] = 255
    img = Image.fromarray(arr, "RGBA")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((6, 6, w - 7, h - 7), radius=22, outline=(*rim_col, 255), width=12)
    draw.rounded_rectangle((18, 18, w - 19, h - 19), radius=16, outline=(255, 232, 165, 220), width=3)
    draw.rounded_rectangle((22, 22, w - 23, h - 23), radius=14, outline=(52, 30, 12, 190), width=3)
    for rx, ry in ((28, 28), (w - 29, 28), (28, h - 29), (w - 29, h - 29)):
        _draw_rivet(draw, rx, ry, r=6)
    img.putalpha(_rounded_mask(size, radius=22, inset=4))
    return img


def make_launch_icon_dust_grimoires(size: int = 256) -> Image.Image:
    """256x256 crisp dark-ink leather grimoire tome & feather duster icon."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    ink = (34, 20, 10, 255)
    gold_ink = (255, 232, 160, 235)

    # Tilted open/stacked spellbook grimoire
    draw.polygon([(40, 152), (144, 122), (192, 182), (86, 214)], fill=ink, outline=gold_ink, width=4)
    draw.polygon([(40, 152), (40, 174), (86, 234), (192, 202), (192, 182), (86, 214)], fill=(68, 42, 22, 255), outline=ink, width=4)
    draw.line([(90, 162), (140, 148)], fill=gold_ink, width=5)
    draw.line([(104, 182), (154, 168)], fill=gold_ink, width=4)

    # Diagonal feather duster handle, ferrule & fanned plume petals
    draw.line([(114, 122), (148, 86)], fill=ink, width=10)
    draw.ellipse((142, 78, 158, 94), fill=gold_ink, outline=ink, width=2)
    plume_origin = (152, 82)
    for deg_off in (-38, -14, 10, 34):
        ang = math.radians(-42 + deg_off)
        tip = (plume_origin[0] + 66 * math.cos(ang), plume_origin[1] + 66 * math.sin(ang))
        perp = (-math.sin(ang), math.cos(ang))
        mid = (plume_origin[0] + 44 * math.cos(ang), plume_origin[1] + 44 * math.sin(ang))
        petal = [
            plume_origin,
            (mid[0] + 15 * perp[0], mid[1] + 15 * perp[1]),
            tip,
            (mid[0] - 15 * perp[0], mid[1] - 15 * perp[1]),
        ]
        draw.polygon(petal, fill=ink, outline=gold_ink, width=3)

    # Floating arcane dust sparkles
    for sx, sy, sr in ((66, 72, 12), (96, 46, 9), (210, 126, 11)):
        draw.polygon([(sx, sy - sr), (sx + 4, sy - 4), (sx + sr, sy), (sx + 4, sy + 4), (sx, sy + sr), (sx - 4, sy + 4), (sx - sr, sy), (sx - 4, sy - 4)], fill=ink, outline=gold_ink)
    return img


def make_launch_icon_feed_familiar(size: int = 256) -> Image.Image:
    """256x256 crisp dark-ink owl/cat familiar & offering bowl icon."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    ink = (34, 20, 10, 255)
    gold_ink = (255, 232, 160, 240)

    # Perched owl-cat familiar silhouette on left-center with wing contours
    draw.ellipse((54, 88, 136, 196), fill=ink, outline=gold_ink, width=3)  # body
    draw.arc((60, 102, 102, 182), start=90, end=270, fill=gold_ink, width=3)
    draw.arc((88, 102, 130, 182), start=270, end=90, fill=gold_ink, width=3)
    draw.ellipse((62, 46, 128, 110), fill=ink, outline=gold_ink, width=3)  # head
    draw.polygon([(68, 60), (56, 32), (84, 52)], fill=ink, outline=gold_ink, width=2)   # ear tuft L
    draw.polygon([(122, 60), (134, 32), (106, 52)], fill=ink, outline=gold_ink, width=2)  # ear tuft R
    draw.ellipse((74, 68, 90, 84), fill=gold_ink)   # eye L
    draw.ellipse((100, 68, 116, 84), fill=gold_ink)  # eye R
    draw.polygon([(91, 82), (99, 82), (95, 92)], fill=gold_ink)  # beak

    # Offering chalice/bowl filled with star-treats on lower right
    draw.chord((134, 152, 224, 214), start=0, end=180, fill=ink, outline=gold_ink, width=4)
    draw.rectangle((132, 174, 226, 184), fill=ink, outline=gold_ink, width=2)
    for tx, ty in ((160, 162), (180, 156), (200, 164)):
        draw.ellipse((tx - 9, ty - 9, tx + 9, ty + 9), fill=ink, outline=gold_ink, width=3)
    return img


def make_launch_icon_warm_tea(size: int = 256) -> Image.Image:
    """256x256 crisp dark-ink wizard's ornate teacup, saucer & rising steam icon."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    ink = (34, 20, 10, 255)
    gold_ink = (255, 232, 160, 240)

    # Saucer base
    draw.ellipse((44, 188, 202, 218), fill=ink, outline=gold_ink, width=4)
    # Teacup bowl + handle anchored flush against cup body
    draw.arc((168, 134, 216, 182), start=265, end=95, fill=ink, width=12)
    draw.arc((170, 136, 214, 180), start=265, end=95, fill=gold_ink, width=3)
    draw.chord((60, 96, 184, 198), start=0, end=180, fill=ink, outline=gold_ink, width=4)
    draw.rectangle((62, 128, 182, 154), fill=ink)
    draw.ellipse((60, 116, 184, 142), fill=(68, 42, 22, 255), outline=gold_ink, width=4)

    # Three curling steam ribbons rising cleanly above rim
    for sx in (92, 122, 152):
        pts = [(sx, 106), (sx - 10, 86), (sx + 10, 64), (sx - 4, 42)]
        draw.line(pts, fill=ink, width=9, joint="curve")
        draw.line(pts, fill=gold_ink, width=3, joint="curve")
    return img


def make_launch_rune_switch(on: bool = False, size: tuple[int, int] = (128, 192)) -> Image.Image:
    """128x192 mahogany & brass toggle housing for X/Y/Z Harmonic Conduit switches."""
    w, h = size
    img = make_wood_panel(size, C_SIDEBAR, C_BRASS, C_GOLD, radius=12, border_w=5)
    draw = ImageDraw.Draw(img)
    # Recessed brass slot channel
    draw.rounded_rectangle((32, 30, w - 33, h - 31), radius=10, fill=(14, 9, 6, 255), outline=(*C_BRASS, 220), width=3)

    if on:
        # Lever flipped UP + illuminated Ember-Gold / Aether jewel indicator
        draw.rounded_rectangle((28, 28, w - 29, 98), radius=10, fill=(*C_GOLD, 255), outline=(*C_EMBER, 255), width=4)
        draw.ellipse((w // 2 - 14, 48, w // 2 + 14, 76), fill=(*C_EMBER, 255), outline=(255, 245, 210, 255), width=2)
        draw.ellipse((w // 2 - 12, h - 54, w // 2 + 12, h - 30), fill=(*C_AETHER, 230), outline=(*C_GOLD, 220), width=2)
    else:
        # Lever flipped DOWN + muted dark bronze plate
        draw.rounded_rectangle((28, h - 99, w - 29, h - 29), radius=10, fill=(*C_BRONZE_SEL, 255), outline=(*C_BRASS, 255), width=4)
        draw.ellipse((w // 2 - 12, 34, w // 2 + 12, 58), fill=(46, 30, 18, 255), outline=(*C_BRASS, 180), width=2)
    return img


def generate_all(write_qa: bool = True) -> list[Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)

    assets: dict[str, Image.Image] = {
        "T_UI_FF_Panel_Mahogany": make_wood_panel((256, 256), C_MAHOGANY, C_BRASS, C_AETHER, radius=14, border_w=6, rune_alpha=95),
        "T_UI_FF_Panel_SidebarWalnut": make_wood_panel((256, 256), C_SIDEBAR, C_BRASS, C_GOLD, radius=12, border_w=5),
        "T_UI_FF_Panel_AgedOak": make_wood_panel((256, 256), C_AGED_OAK, C_GOLD, C_GOLD, radius=12, border_w=5, rune_alpha=85),
        "T_UI_FF_Input_WalnutField": make_wood_panel((256, 48), C_SIDEBAR, C_BRASS, C_GOLD, radius=8, border_w=3),
        "T_UI_FF_SubHeader_BrassBar": make_sub_header_bar((256, 44)),
        "T_UI_FF_Tab_Inactive": make_tab_plate(active=False, size=(192, 48)),
        "T_UI_FF_Tab_Active": make_tab_plate(active=True, size=(192, 48)),
        "T_UI_FF_Selection_BrassGlow": make_wood_panel((192, 64), C_BRONZE_SEL, C_GOLD, C_GOLD, radius=8, border_w=3),
        "T_UI_FF_Banner_WarningParchment": make_warning_banner((384, 72)),
        "T_UI_FF_Keep_CourierCrest": make_keep_courier_crest((256, 256)),
        "T_UI_FF_Grid_AetherNotice": make_grid_aether_notice((256, 128)),
        "T_UI_FF_Cover_BrassHatch": make_cover_brass_hatch((384, 160)),
        "T_UI_FF_Panel_Parchment": make_parchment_panel((256, 256)),
        "T_UI_FF_Header_BrassPlaque": make_brass_plaque((256, 64)),
        "T_UI_FF_Btn_Normal": make_wood_panel((192, 64), C_AGED_OAK, C_BRASS, C_GOLD, radius=10, border_w=4, rune_alpha=65, joinery=False),
        "T_UI_FF_Btn_Hover": make_wood_panel((192, 64), C_AGED_OAK, C_AETHER, C_AETHER, radius=10, border_w=4, rune_alpha=210, joinery=False),
        "T_UI_FF_Btn_Pressed": make_wood_panel((192, 64), C_MAHOGANY, C_GOLD, C_AETHER, radius=10, border_w=4, rune_alpha=180, joinery=False),
        "T_UI_FF_Slot_CopperFelt": make_slot_copper_felt(active=False, size=(128, 128)),
        "T_UI_FF_Slot_ActiveRune": make_slot_copper_felt(active=True, size=(128, 128)),
        "T_UI_FF_Tube_Frame": make_tube_frame((256, 48)),
        "T_UI_FF_Tube_FillAether": make_tube_fill(C_AETHER, (256, 40)),
        "T_UI_FF_Tube_FillEmber": make_tube_fill(C_EMBER, (256, 40)),
        "T_UI_FF_Tube_FillCrimson": make_tube_fill(C_CRIMSON, (256, 40)),
        "T_UI_FF_Slider_WoodTrack": make_slider_track((256, 32)),
        "T_UI_FF_Slider_BrassLever": make_slider_lever((40, 56)),
        "T_UI_FF_Gear_Small": make_gear(128, teeth=8, color_rgb=C_BRASS),
        "T_UI_FF_Gear_Large": make_gear(256, teeth=14, color_rgb=C_COPPER),
        "T_UI_FF_Gauge_BrassDial": make_gauge_dial(256),
        "T_UI_FF_Gauge_Needle": make_gauge_needle(128),
        "T_UI_FF_Gauge_Glass": make_gauge_glass(256),
        "T_UI_FF_Compass_AstrolabeRing": make_compass_astrolabe(512),
        "T_UI_FF_Radial_WoodWheel": make_radial_wheel(512),
        "T_UI_FF_Hotbar_Beam": make_wood_panel((512, 80), C_MAHOGANY, C_BRASS, C_AETHER, radius=12, border_w=5, rune_alpha=120, joinery=False),
        "T_UI_FF_Grimoire_Backdrop": make_wood_panel((512, 384), C_MAHOGANY, C_GOLD, C_AETHER, radius=16, border_w=8, rune_alpha=130, joinery=True),
        "T_UI_FF_Socket_InputArrow": make_io_arrow(output=False, size=64),
        "T_UI_FF_Socket_OutputArrow": make_io_arrow(output=True, size=64),
        "T_UI_FF_Spire_Backdrop": make_spire_backdrop((1024, 576)),
        "T_UI_FF_Spire_Phase0": make_spire_phase_blueprint(0, 512),
        "T_UI_FF_Spire_Phase1": make_spire_phase_blueprint(1, 512),
        "T_UI_FF_Spire_Phase2": make_spire_phase_blueprint(2, 512),
        "T_UI_FF_Spire_Phase3": make_spire_phase_blueprint(3, 512),
        "T_UI_FF_Spire_Phase4": make_spire_phase_blueprint(4, 512),
        "T_UI_FF_Spire_SlotCard": make_wood_panel((256, 128), C_AGED_OAK, C_BRASS, C_GOLD, radius=10, border_w=4),
        "T_UI_FF_Launch_ConsoleBG": make_launch_console_bg((1546, 1024)),
        "T_UI_FF_Launch_AstrolabeKnob": make_launch_astrolabe_knob(512),
        "T_UI_FF_Launch_AscensionLever": make_launch_ascension_lever((512, 128)),
        "T_UI_FF_Launch_SliderHandle": make_launch_slider_handle((96, 40)),
        "T_UI_FF_Launch_DustGrimoires": make_launch_icon_dust_grimoires(256),
        "T_UI_FF_Launch_FeedFamiliar": make_launch_icon_feed_familiar(256),
        "T_UI_FF_Launch_WarmTea": make_launch_icon_warm_tea(256),
        "T_UI_FF_Launch_RitualBtnNormal": make_launch_ritual_button(active=False, size=(256, 256)),
        "T_UI_FF_Launch_RitualBtnGlow": make_launch_ritual_button(active=True, size=(256, 256)),
        "T_UI_FF_Launch_RuneSwitchOff": make_launch_rune_switch(on=False, size=(128, 192)),
        "T_UI_FF_Launch_RuneSwitchOn": make_launch_rune_switch(on=True, size=(128, 192)),
    }

    written: list[Path] = []
    manifest_icons: list[dict[str, str]] = []
    for name, img in assets.items():
        out_path = OUT_DIR / f"{name}.png"
        img.save(out_path, "PNG")
        written.append(out_path)
        manifest_icons.append({
            "name": name,
            "dest_folder": "/FantisFactoryIcons/UI/Theme",
            "file": str(out_path.relative_to(REPO_ROOT)),
            "kind": "ui_clamp",
        })

    MANIFEST_PATH.write_text(json.dumps({"save_dirs": ["/FantisFactoryIcons/UI/Theme"], "icons": manifest_icons}, indent=2) + "\n", encoding="utf-8")

    if write_qa:
        cols = 5
        cell_w, cell_h = 220, 150
        rows = math.ceil(len(assets) / cols)
        sheet = Image.new("RGBA", (cols * cell_w, rows * cell_h), (43, 46, 52, 255))
        sdraw = ImageDraw.Draw(sheet)
        for idx, (name, img) in enumerate(assets.items()):
            r, c = divmod(idx, cols)
            x0, y0 = c * cell_w, r * cell_h
            thumb = img.copy()
            thumb.thumbnail((cell_w - 20, cell_h - 32), Image.Resampling.LANCZOS)
            tx = x0 + (cell_w - thumb.width) // 2
            ty = y0 + (cell_h - 24 - thumb.height) // 2
            sheet.alpha_composite(thumb, (tx, ty))
            sdraw.text((x0 + 8, y0 + cell_h - 18), name.replace("T_UI_FF_", ""), fill=(245, 230, 200, 255))
        sheet.save(QA_SHEET_PATH, "PNG")

    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate FantisFactory Magical Steampunk Wood UI theme textures.")
    parser.add_argument("--no-qa", action="store_true", help="Skip /tmp/qa_ui_theme_sheet.png generation")
    args = parser.parse_args()
    written = generate_all(write_qa=not args.no_qa)
    print(f"Generated {len(written)} UI theme textures -> {OUT_DIR}")
    print(f"Wrote UE import manifest -> {MANIFEST_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
