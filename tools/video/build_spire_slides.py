#!/usr/bin/env python3
"""
Generate animated medieval parchment Space Elevator ("Spire of Ascension")
slideshow layers, UE5 import manifest, C++ slide layout manifest, and 5 QA
contact sheets matching Master Aldric's Phases 1-5 voiceovers and the
FantisFactory Drop Pod intro cinematic aesthetic.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
sys.path.insert(0, str(REPO_ROOT / "tools" / "video"))

from generate_sender_logo_textures import remove_chroma_green  # noqa: E402
from build_intro_video import find_font, make_guild_seal, make_parchment_canvas  # noqa: E402

INTRO_PLATES_DIR = REPO_ROOT / "assets" / "video" / "intro_plates"
SPIRE_PLATES_DIR = REPO_ROOT / "assets" / "video" / "spire_plates"
OUT_ROOT = REPO_ROOT / "assets" / "video" / "spire_slides"
UE_LAYERS_DIR = OUT_ROOT / "ue_layers"
UE_MANIFEST_PATH = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest_spire_slides.json"
CPP_MANIFEST_PATH = (
    REPO_ROOT
    / "FantisFactory"
    / "Source"
    / "FantisFactory"
    / "Private"
    / "UI"
    / "FantisSpireSlidesManifestGenerated.inl"
)

VIRTUAL_W = 1280
VIRTUAL_H = 720
SS = 2  # 2x supersampling (2560x1440) for razor-sharp serif typography and filigree

FONT_SERIF_BOLD_PATHS = [
    "/home/drakkhis/.local/share/fonts/windows/georgiab.ttf",
    "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
]
FONT_SERIF_REG_PATHS = [
    "/home/drakkhis/.local/share/fonts/windows/georgia.ttf",
    "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/TTF/DejaVuSerif.ttf",
]
FONT_SERIF_ITALIC_PATHS = [
    "/home/drakkhis/.local/share/fonts/windows/georgiai.ttf",
    "/usr/share/fonts/liberation/LiberationSerif-Italic.ttf",
    "/usr/share/fonts/TTF/DejaVuSerif-Italic.ttf",
]

# Palette aligned with build_intro_video.py
INK_DARK = (38, 24, 14, 255)
INK_CRIMSON = (128, 34, 22, 255)
INK_WARM = (94, 62, 26, 255)
GOLD_BRIGHT = (224, 178, 84, 255)
GOLD_MID = (182, 138, 56, 255)
GOLD_DARK = (128, 92, 34, 255)
IRONWOOD_BG = (30, 21, 15, 242)
CREAM_GOLD = (248, 230, 182, 255)
CREAM_SOFT = (232, 208, 154, 255)
PARCHMENT_CARD = (246, 235, 208, 240)
STAMP_RED = (118, 24, 24, 246)
STAMP_TEXT = (252, 238, 192, 255)


@dataclass
class BeatSpec:
    slot_id: str
    tex_name: str
    x: int
    y: int
    w: int
    h: int
    start_sec: float
    anim_dur_sec: float
    anim_style: str  # FadeIn, SlideDown, SlideUp, SlideLeft, SlideRight, ScalePop, StampSlam, WipeRight


@dataclass
class SlideSpec:
    slide_id: int
    class_name: str
    phase: int
    slide_idx: int
    message_asset: str
    start_sub_idx: int
    slide_start_sec: float
    display_duration_sec: float
    hero_tex: str  # Empty if no center hero crest
    hero_x: int
    hero_y: int
    hero_w: int
    hero_h: int
    astrolabe_cx: int
    astrolabe_cy: int
    astrolabe_alpha: float
    show_guild_seal: bool = True
    beats: list[BeatSpec] = field(default_factory=list)


class FontKit:
    def __init__(self) -> None:
        self._cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}

    def get(self, style: str, size_1x: int) -> ImageFont.FreeTypeFont:
        key = (style, size_1x)
        if key not in self._cache:
            if style == "bold":
                paths = FONT_SERIF_BOLD_PATHS
            elif style == "italic":
                paths = FONT_SERIF_ITALIC_PATHS
            else:
                paths = FONT_SERIF_REG_PATHS
            self._cache[key] = find_font(paths, size_1x * SS)
        return self._cache[key]


def _ue_tex_path(tex_name: str) -> str:
    return f"/FantisFactory/UI/Slides/{tex_name}.{tex_name}"


def _crop_and_save_layer(canvas_2x: Image.Image, tex_name: str, pad_1x: int = 2) -> tuple[int, int, int, int]:
    """Crop a 2x RGBA canvas to tight non-empty bounds, downsample to 1x, and save PNG."""
    alpha = np.asarray(canvas_2x)[:, :, 3]
    ys, xs = np.nonzero(alpha > 2)
    if len(xs) == 0 or len(ys) == 0:
        raise RuntimeError(f"Empty sprite generated for {tex_name}")

    pad_2x = pad_1x * SS
    x0 = max(0, ((int(xs.min()) - pad_2x) // SS) * SS)
    y0 = max(0, ((int(ys.min()) - pad_2x) // SS) * SS)
    x1 = min(canvas_2x.width, ((int(xs.max()) + 1 + pad_2x + SS - 1) // SS) * SS)
    y1 = min(canvas_2x.height, ((int(ys.max()) + 1 + pad_2x + SS - 1) // SS) * SS)

    cropped_2x = canvas_2x.crop((x0, y0, x1, y1))
    w1 = max(2, (x1 - x0) // SS)
    h1 = max(2, (y1 - y0) // SS)
    out_1x = cropped_2x.resize((w1, h1), Image.Resampling.LANCZOS)

    out_path = UE_LAYERS_DIR / f"{tex_name}.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_1x.save(out_path, "PNG")
    return (x0 // SS, y0 // SS, w1, h1)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), cand, font=font)
        if (bbox[2] - bbox[0]) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _draw_centered_text(
    draw: ImageDraw.ImageDraw,
    cx: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    shadow: tuple[int, int, int, int] = (8, 5, 2, 200),
    shadow_off: tuple[int, int] = (2 * SS, 2 * SS),
) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = cx - tw // 2 - bbox[0]
    ty = y - bbox[1]
    if shadow[3] > 0:
        draw.text((tx + shadow_off[0], ty + shadow_off[1]), text, font=font, fill=shadow)
    draw.text((tx, ty), text, font=font, fill=fill)
    return th


def _draw_diamond(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, fill: tuple[int, int, int, int], outline: tuple[int, int, int, int]) -> None:
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    draw.polygon(pts, fill=fill, outline=outline)


def _draw_ironwood_plaque_box(
    canvas: Image.Image,
    rect: tuple[int, int, int, int],
    label: str,
    font: ImageFont.FreeTypeFont,
    fill_text: tuple[int, int, int, int] = CREAM_GOLD,
    fonts_kit: FontKit | None = None,
    base_font_size_1x: int | None = None,
) -> None:
    x0, y0, x1, y1 = rect
    draw = ImageDraw.Draw(canvas)
    rad = 10 * SS
    draw.rounded_rectangle([x0 + 3 * SS, y0 + 4 * SS, x1 + 3 * SS, y1 + 4 * SS], radius=rad, fill=(12, 8, 5, 130))
    draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=IRONWOOD_BG)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=GOLD_BRIGHT, width=2 * SS)
    draw.rounded_rectangle([x0 + 5 * SS, y0 + 5 * SS, x1 - 5 * SS, y1 - 5 * SS], radius=max(2, rad - 3 * SS), outline=(164, 124, 52, 210), width=max(1, SS))

    cy = (y0 + y1) // 2
    dia_off = 18 * SS
    _draw_diamond(draw, x0 + dia_off, cy, 5 * SS, GOLD_BRIGHT, (74, 50, 18, 255))
    _draw_diamond(draw, x1 - dia_off, cy, 5 * SS, GOLD_BRIGHT, (74, 50, 18, 255))

    max_inner_w = (x1 - x0) - (dia_off * 2 + 28 * SS)
    chosen_font = font
    if fonts_kit is not None and base_font_size_1x is not None:
        sz = base_font_size_1x
        while sz > 11:
            cand = fonts_kit.get("bold", sz)
            cb = draw.textbbox((0, 0), label, font=cand)
            if (cb[2] - cb[0]) <= max_inner_w:
                chosen_font = cand
                break
            sz -= 1
            chosen_font = cand

    bbox = draw.textbbox((0, 0), label, font=chosen_font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (x0 + x1 - tw) // 2 - bbox[0]
    ty = (y0 + y1 - th) // 2 - bbox[1] - SS
    draw.text((tx + 2 * SS, ty + 2 * SS), label, font=chosen_font, fill=(6, 4, 2, 225))
    draw.text((tx, ty), label, font=chosen_font, fill=fill_text)


def _load_icon_rgba(rel_or_abs: Path | str, chroma_key: bool = False) -> Image.Image:
    p = Path(rel_or_abs)
    if not p.is_absolute():
        p = REPO_ROOT / p
    if not p.exists():
        raise FileNotFoundError(f"Missing icon source: {p}")
    with Image.open(p) as im:
        if chroma_key:
            return remove_chroma_green(im)
        return im.convert("RGBA")


def _fit_icon_center(canvas: Image.Image, icon: Image.Image, cx: int, cy: int, box_w: int, box_h: int) -> None:
    alpha = np.asarray(icon)[:, :, 3]
    ys, xs = np.nonzero(alpha > 8)
    if len(xs) > 0 and len(ys) > 0:
        cropped = icon.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    else:
        cropped = icon
    scale = min(box_w / cropped.width, box_h / cropped.height)
    nw = max(2, int(round(cropped.width * scale)))
    nh = max(2, int(round(cropped.height * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.alpha_composite(resized, (cx - nw // 2, cy - nh // 2))


def _make_shared_assets(crest_plate: Image.Image) -> dict[str, str]:
    """Build shared backgrounds, animated rings, ember motes, seal, arrow, and hero crests."""
    shared_paths: dict[str, str] = {}

    # 1. Parchment Canvas (1280x720 RGB) matching Drop Pod intro
    parchment_full = make_parchment_canvas(crest_plate)
    # Soft elliptical vignette
    y_lin = np.linspace(-1.0, 1.0, 1080, dtype=np.float32)[:, None]
    x_lin = np.linspace(-1.0, 1.0, 1920, dtype=np.float32)[None, :]
    r2 = (x_lin * x_lin) * 0.90 + (y_lin * y_lin) * 1.05
    vig = 1.0 - 0.22 * np.clip((r2 - 0.42) / 1.15, 0.0, 1.0) ** 1.35
    parchment_arr = np.clip(np.asarray(parchment_full, dtype=np.float32) * vig[:, :, None], 0, 255).astype(np.uint8)
    parchment_1x = Image.fromarray(parchment_arr, mode="RGB").resize((VIRTUAL_W, VIRTUAL_H), Image.Resampling.LANCZOS)
    p_canvas_name = "T_FF_Slide_ParchmentCanvas"
    parchment_1x.save(UE_LAYERS_DIR / f"{p_canvas_name}.png", "PNG")
    shared_paths["parchment"] = _ue_tex_path(p_canvas_name)

    # 2. Rotating Astrolabe Outer (680x680 RGBA) & Inner (480x480 RGBA)
    def build_astrolabe_ring(tex_name: str, size_1x: int, radii_1x: list[int], ticks: bool) -> str:
        s2 = size_1x * SS
        img = Image.new("RGBA", (s2, s2), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        cx = s2 // 2
        cy = s2 // 2
        gold_ring = (204, 156, 62, 215)
        gold_soft = (176, 132, 48, 160)
        for idx, r1 in enumerate(radii_1x):
            rad = r1 * SS
            d.arc([cx - rad, cy - rad, cx + rad, cy + rad], start=10 + idx * 35, end=145 + idx * 35, fill=gold_ring, width=2 * SS)
            d.arc([cx - rad, cy - rad, cx + rad, cy + rad], start=190 + idx * 35, end=325 + idx * 35, fill=gold_ring, width=2 * SS)
            d.ellipse([cx - rad + 4 * SS, cy - rad + 4 * SS, cx + rad - 4 * SS, cy + rad - 4 * SS], outline=(188, 144, 58, 75), width=SS)
            if ticks and idx == 0:
                for deg in range(0, 360, 15):
                    a = math.radians(deg)
                    r_in = rad - (12 * SS if deg % 45 == 0 else 6 * SS)
                    d.line(
                        [(cx + rad * math.cos(a), cy + rad * math.sin(a)), (cx + r_in * math.cos(a), cy + r_in * math.sin(a))],
                        fill=gold_soft,
                        width=2 * SS if deg % 45 == 0 else SS,
                    )
                    if deg % 90 == 0:
                        _draw_diamond(
                            d,
                            int(round(cx + (rad + 7 * SS) * math.cos(a))),
                            int(round(cy + (rad + 7 * SS) * math.sin(a))),
                            4 * SS,
                            gold_ring,
                            (110, 80, 28, 220),
                        )
        out = img.resize((size_1x, size_1x), Image.Resampling.LANCZOS)
        out.save(UE_LAYERS_DIR / f"{tex_name}.png", "PNG")
        return _ue_tex_path(tex_name)

    shared_paths["astrolabe_outer"] = build_astrolabe_ring("T_FF_Slide_AstrolabeOuter", 640, [295, 250], True)
    shared_paths["astrolabe_inner"] = build_astrolabe_ring("T_FF_Slide_AstrolabeInner", 440, [196, 158], False)

    # 3. Arcane Guild Wax Seal (192x192 RGBA, 2x supersampled with crisp proportional spire & rays)
    seal_s2 = 192 * SS
    seal_2x = Image.new("RGBA", (seal_s2, seal_s2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(seal_2x)
    sc = seal_s2 // 2
    sd.ellipse([10 * SS, 14 * SS, seal_s2 - 10 * SS, seal_s2 - 6 * SS], fill=(12, 8, 5, 140))
    r_out = sc - 14 * SS
    sd.ellipse([sc - r_out, sc - r_out, sc + r_out, sc + r_out], fill=(108, 24, 22, 250), outline=(228, 182, 86, 255), width=6 * SS)
    r_mid = r_out - 12 * SS
    sd.ellipse([sc - r_mid, sc - r_mid, sc + r_mid, sc + r_mid], outline=(244, 210, 128, 230), width=2 * SS)
    for i in range(8):
        ang = math.radians(i * 45.0)
        r1 = r_mid - 3 * SS
        r2 = r_mid - (18 * SS if i % 2 == 0 else 10 * SS)
        sd.line(
            [(sc + r1 * math.cos(ang), sc + r1 * math.sin(ang)), (sc + r2 * math.cos(ang), sc + r2 * math.sin(ang))],
            fill=(242, 202, 112, 240),
            width=3 * SS if i % 2 == 0 else 2 * SS,
        )
    spire_pts = [
        (sc, sc - 44 * SS),
        (sc + 11 * SS, sc + 4 * SS),
        (sc + 19 * SS, sc + 34 * SS),
        (sc - 19 * SS, sc + 34 * SS),
        (sc - 11 * SS, sc + 4 * SS),
    ]
    sd.polygon(spire_pts, fill=(242, 214, 144, 250), outline=(56, 32, 12, 255))
    core_pts = [(sc, sc - 20 * SS), (sc + 8 * SS, sc - 4 * SS), (sc, sc + 14 * SS), (sc - 8 * SS, sc - 4 * SS)]
    sd.polygon(core_pts, fill=(104, 238, 228, 255))
    seal = seal_2x.resize((192, 192), Image.Resampling.LANCZOS)
    seal_name = "T_FF_Slide_GuildSeal"
    seal.save(UE_LAYERS_DIR / f"{seal_name}.png", "PNG")
    shared_paths["guild_seal"] = _ue_tex_path(seal_name)

    # 4. Golden Ember Mote (48x48 RGBA)
    mote_size = 48
    yy, xx = np.mgrid[0:mote_size, 0:mote_size].astype(np.float32)
    dist = np.sqrt(((xx - (mote_size - 1) * 0.5) / 20.0) ** 2 + ((yy - (mote_size - 1) * 0.5) / 20.0) ** 2)
    glow = np.clip(1.0 - dist, 0.0, 1.0) ** 2.2
    core = np.clip(1.0 - dist * 2.1, 0.0, 1.0) ** 1.6
    mote_rgba = np.zeros((mote_size, mote_size, 4), dtype=np.uint8)
    mote_rgba[:, :, 0] = np.clip(248 * glow + 255 * core, 0, 255).astype(np.uint8)
    mote_rgba[:, :, 1] = np.clip(192 * glow + 240 * core, 0, 255).astype(np.uint8)
    mote_rgba[:, :, 2] = np.clip(88 * glow + 185 * core, 0, 255).astype(np.uint8)
    mote_rgba[:, :, 3] = np.clip(glow * 255.0, 0, 255).astype(np.uint8)
    mote_name = "T_FF_Slide_EmberMote"
    Image.fromarray(mote_rgba, mode="RGBA").save(UE_LAYERS_DIR / f"{mote_name}.png", "PNG")
    shared_paths["ember_mote"] = _ue_tex_path(mote_name)

    # 5. Guild Crest Circular Feathered Cutout (640x640 RGBA)
    crest_crop = crest_plate.crop((520, 85, 1400, 965)).resize((640, 640), Image.Resampling.LANCZOS).convert("RGBA")
    cy_grid, cx_grid = np.mgrid[0:640, 0:640].astype(np.float32)
    dr = np.sqrt(((cx_grid - 320.0) / 306.0) ** 2 + ((cy_grid - 320.0) / 306.0) ** 2)
    crest_alpha = np.clip(1.0 - (dr - 0.78) / 0.18, 0.0, 1.0) ** 1.5
    c_arr = np.asarray(crest_crop, dtype=np.uint8).copy()
    c_arr[:, :, 3] = np.clip(crest_alpha * 255.0, 0, 255).astype(np.uint8)
    crest_name = "T_FF_Slide_GuildCrest"
    Image.fromarray(c_arr, mode="RGBA").save(UE_LAYERS_DIR / f"{crest_name}.png", "PNG")
    shared_paths["guild_crest"] = _ue_tex_path(crest_name)

    # 6. Phase 5 Radiant Ascension Crest Cutout (640x640 RGBA from plate_spire_p5_ascension.png)
    p5_plate = Image.open(SPIRE_PLATES_DIR / "plate_spire_p5_ascension.png").convert("RGB")
    p5_crop = p5_plate.crop((318, 12, 1058, 752)).resize((640, 640), Image.Resampling.LANCZOS).convert("RGBA")
    dr5 = np.sqrt(((cx_grid - 320.0) / 310.0) ** 2 + ((cy_grid - 320.0) / 310.0) ** 2)
    p5_alpha = np.clip(1.0 - (dr5 - 0.74) / 0.22, 0.0, 1.0) ** 1.5
    p5_arr = np.asarray(p5_crop, dtype=np.uint8).copy()
    p5_arr[:, :, 3] = np.clip(p5_alpha * 255.0, 0, 255).astype(np.uint8)
    p5_crest_name = "T_FF_Slide_AscensionCrest"
    Image.fromarray(p5_arr, mode="RGBA").save(UE_LAYERS_DIR / f"{p5_crest_name}.png", "PNG")
    shared_paths["ascension_crest"] = _ue_tex_path(p5_crest_name)

    # 7. Ornate Gilded Brass Arrow (144x72 RGBA)
    aw, ah = 144 * SS, 72 * SS
    arr_im = Image.new("RGBA", (aw, ah), (0, 0, 0, 0))
    ad = ImageDraw.Draw(arr_im)
    cy_a = ah // 2
    shaft = [
        (14 * SS, cy_a - 10 * SS),
        (82 * SS, cy_a - 10 * SS),
        (82 * SS, cy_a - 24 * SS),
        (134 * SS, cy_a),
        (82 * SS, cy_a + 24 * SS),
        (82 * SS, cy_a + 10 * SS),
        (14 * SS, cy_a + 10 * SS),
        (22 * SS, cy_a),
    ]
    shadow_pts = [(px + 3 * SS, py + 4 * SS) for px, py in shaft]
    ad.polygon(shadow_pts, fill=(14, 9, 4, 155))
    ad.polygon(shaft, fill=GOLD_BRIGHT, outline=(62, 40, 14, 255))
    inner_pts = [
        (28 * SS, cy_a - 5 * SS),
        (87 * SS, cy_a - 5 * SS),
        (87 * SS, cy_a - 14 * SS),
        (122 * SS, cy_a),
        (87 * SS, cy_a + 14 * SS),
        (87 * SS, cy_a + 5 * SS),
        (28 * SS, cy_a + 5 * SS),
    ]
    ad.polygon(inner_pts, fill=(248, 224, 148, 255))
    _draw_diamond(ad, 46 * SS, cy_a, 5 * SS, (128, 34, 22, 255), (62, 40, 14, 255))
    arrow_1x = arr_im.resize((144, 72), Image.Resampling.LANCZOS)
    arrow_name = "T_FF_Slide_GildedArrow"
    arrow_1x.save(UE_LAYERS_DIR / f"{arrow_name}.png", "PNG")
    shared_paths["gilded_arrow"] = _ue_tex_path(arrow_name)

    return shared_paths


def _render_header_beat(
    fonts: FontKit,
    tex_name: str,
    title: str,
    subtitle: str,
    start_sec: float = 0.0,
    anim_dur: float = 0.42,
) -> BeatSpec:
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(c2)
    cx = (VIRTUAL_W * SS) // 2

    f_title = fonts.get("bold", 30)
    bbox = draw.textbbox((0, 0), title, font=f_title)
    pw = max(640 * SS, (bbox[2] - bbox[0]) + 140 * SS)
    pw = min(1040 * SS, pw)
    x0 = cx - pw // 2
    x1 = cx + pw // 2
    _draw_ironwood_plaque_box(c2, (x0, 22 * SS, x1, 80 * SS), title, f_title)

    f_sub = fonts.get("bold", 20)
    sbbox = draw.textbbox((0, 0), subtitle, font=f_sub)
    sw = sbbox[2] - sbbox[0]
    line_y = 104 * SS
    _draw_centered_text(
        draw,
        cx,
        92 * SS,
        subtitle,
        f_sub,
        fill=INK_CRIMSON,
        shadow=(252, 240, 212, 210),
        shadow_off=(SS, SS),
    )
    half_gap = sw // 2 + 18 * SS
    line_outer = min(560 * SS, max(half_gap + 90 * SS, 380 * SS))
    if line_outer > half_gap + 14 * SS:
        draw.line([(cx - line_outer, line_y), (cx - half_gap, line_y)], fill=GOLD_DARK, width=2 * SS)
        draw.line([(cx + half_gap, line_y), (cx + line_outer, line_y)], fill=GOLD_DARK, width=2 * SS)
        _draw_diamond(draw, cx - half_gap, line_y, 4 * SS, GOLD_BRIGHT, GOLD_DARK)
        _draw_diamond(draw, cx + half_gap, line_y, 4 * SS, GOLD_BRIGHT, GOLD_DARK)

    x, y, w, h = _crop_and_save_layer(c2, tex_name)
    return BeatSpec("header", tex_name, x, y, w, h, start_sec, anim_dur, "SlideDown")


def _render_plaque_beat(
    fonts: FontKit,
    slot_id: str,
    tex_name: str,
    text: str,
    center_y_1x: int,
    start_sec: float,
    anim_style: str = "SlideUp",
    anim_dur: float = 0.42,
    font_size_1x: int = 24,
    min_w_1x: int = 580,
    max_w_1x: int = 920,
    height_1x: int = 58,
) -> BeatSpec:
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(c2)
    f = fonts.get("bold", font_size_1x)
    bbox = draw.textbbox((0, 0), text, font=f)
    pw = max(min_w_1x * SS, (bbox[2] - bbox[0]) + 110 * SS)
    pw = min(max_w_1x * SS, pw)
    cx = (VIRTUAL_W * SS) // 2
    cy = center_y_1x * SS
    hh = (height_1x * SS) // 2
    _draw_ironwood_plaque_box(c2, (cx - pw // 2, cy - hh, cx + pw // 2, cy + hh), text, f)
    x, y, w, h = _crop_and_save_layer(c2, tex_name)
    return BeatSpec(slot_id, tex_name, x, y, w, h, start_sec, anim_dur, anim_style)


def _render_ribbon_beat(
    fonts: FontKit,
    slot_id: str,
    tex_name: str,
    text: str,
    cx_1x: int,
    cy_1x: int,
    start_sec: float,
    anim_style: str = "FadeIn",
    anim_dur: float = 0.40,
    font_size_1x: int = 19,
) -> BeatSpec:
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(c2)
    f = fonts.get("bold", font_size_1x)
    bbox = draw.textbbox((0, 0), text, font=f)
    pw = (bbox[2] - bbox[0]) + 92 * SS
    ph = 38 * SS
    cx, cy = cx_1x * SS, cy_1x * SS
    x0, y0, x1, y1 = cx - pw // 2, cy - ph // 2, cx + pw // 2, cy + ph // 2

    draw.rounded_rectangle([x0 + 2 * SS, y0 + 2 * SS, x1 + 2 * SS, y1 + 2 * SS], radius=8 * SS, fill=(14, 9, 4, 90))
    draw.rounded_rectangle([x0, y0, x1, y1], radius=8 * SS, fill=(244, 228, 190, 244), outline=GOLD_DARK, width=2 * SS)
    draw.rounded_rectangle([x0 + 4 * SS, y0 + 4 * SS, x1 - 4 * SS, y1 - 4 * SS], radius=6 * SS, outline=GOLD_BRIGHT, width=SS)
    _draw_diamond(draw, x0 + 18 * SS, cy, 5 * SS, INK_CRIMSON, GOLD_DARK)
    _draw_diamond(draw, x1 - 18 * SS, cy, 5 * SS, INK_CRIMSON, GOLD_DARK)
    _draw_centered_text(draw, cx, y0 + 8 * SS, text, f, fill=INK_DARK, shadow=(255, 248, 224, 200), shadow_off=(SS, SS))
    x, y, w, h = _crop_and_save_layer(c2, tex_name)
    return BeatSpec(slot_id, tex_name, x, y, w, h, start_sec, anim_dur, anim_style)


def _render_wax_stamp_beat(
    fonts: FontKit,
    slot_id: str,
    tex_name: str,
    text: str,
    cx_1x: int,
    cy_1x: int,
    angle_deg: float,
    start_sec: float,
    font_size_1x: int = 21,
) -> BeatSpec:
    """Render an angled crimson-and-gold wax-ribbon seal stamp on transparent canvas."""
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    f = fonts.get("bold", font_size_1x)
    tmp_draw = ImageDraw.Draw(c2)
    bbox = tmp_draw.textbbox((0, 0), text, font=f)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    bw = tw + 88 * SS
    bh = max(48 * SS, th + 28 * SS)
    pad = 24 * SS
    stamp = Image.new("RGBA", (bw + pad * 2, bh + pad * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stamp)
    x0, y0, x1, y1 = pad, pad, pad + bw, pad + bh
    rad = 8 * SS
    sd.rounded_rectangle([x0 + 3 * SS, y0 + 4 * SS, x1 + 3 * SS, y1 + 4 * SS], radius=rad, fill=(10, 4, 4, 150))
    sd.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=STAMP_RED)
    sd.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=GOLD_BRIGHT, width=3 * SS)
    sd.rounded_rectangle([x0 + 5 * SS, y0 + 5 * SS, x1 - 5 * SS, y1 - 5 * SS], radius=5 * SS, outline=(242, 206, 118, 215), width=SS)
    cy_s = (y0 + y1) // 2
    _draw_diamond(sd, x0 + 18 * SS, cy_s, 6 * SS, GOLD_BRIGHT, (56, 12, 12, 255))
    _draw_diamond(sd, x1 - 18 * SS, cy_s, 6 * SS, GOLD_BRIGHT, (56, 12, 12, 255))

    tx = (x0 + x1 - tw) // 2 - bbox[0]
    ty = (y0 + y1 - th) // 2 - bbox[1] - SS
    sd.text((tx + 2 * SS, ty + 2 * SS), text, font=f, fill=(24, 4, 4, 225))
    sd.text((tx, ty), text, font=f, fill=STAMP_TEXT)

    rotated = stamp.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    px = max(0, min(c2.width - rotated.width, cx_1x * SS - rotated.width // 2))
    py = max(0, min(c2.height - rotated.height, cy_1x * SS - rotated.height // 2))
    c2.alpha_composite(rotated, (px, py))

    x, y, w, h = _crop_and_save_layer(c2, tex_name)
    return BeatSpec(slot_id, tex_name, x, y, w, h, start_sec, 0.36, "StampSlam")


def _draw_parchment_card_frame(canvas: Image.Image, x0: int, y0: int, x1: int, y1: int, accent_crimson: bool = False) -> None:
    d = ImageDraw.Draw(canvas)
    rad = 12 * SS
    d.rounded_rectangle([x0 + 4 * SS, y0 + 5 * SS, x1 + 4 * SS, y1 + 5 * SS], radius=rad, fill=(18, 11, 6, 120))
    d.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=PARCHMENT_CARD)
    d.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=(78, 54, 30, 235), width=3 * SS)
    inner_col = INK_CRIMSON if accent_crimson else GOLD_BRIGHT
    d.rounded_rectangle([x0 + 6 * SS, y0 + 6 * SS, x1 - 6 * SS, y1 - 6 * SS], radius=max(2, rad - 4 * SS), outline=inner_col, width=2 * SS)
    for cx, cy in ((x0 + 14 * SS, y0 + 14 * SS), (x1 - 14 * SS, y0 + 14 * SS), (x0 + 14 * SS, y1 - 14 * SS), (x1 - 14 * SS, y1 - 14 * SS)):
        _draw_diamond(d, cx, cy, 4 * SS, GOLD_BRIGHT, (78, 54, 30, 230))


def _render_vertical_card_beat(
    fonts: FontKit,
    slot_id: str,
    tex_name: str,
    x_1x: int,
    y_1x: int,
    w_1x: int,
    h_1x: int,
    icon_src: Path | str | None,
    title: str,
    sub_label: str | None,
    start_sec: float,
    anim_style: str = "SlideUp",
    anim_dur: float = 0.42,
    chroma_key: bool = False,
    custom_medallion: str | None = None,
    badge_text: str | None = None,
    italic_sub: bool = False,
) -> BeatSpec:
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    x0, y0 = x_1x * SS, y_1x * SS
    x1, y1 = (x_1x + w_1x) * SS, (y_1x + h_1x) * SS
    _draw_parchment_card_frame(c2, x0, y0, x1, y1)

    d = ImageDraw.Draw(c2)
    cx = (x0 + x1) // 2

    # Compute available icon area inside card
    footer_h = (92 if sub_label else 64) * SS
    if badge_text:
        footer_h += 38 * SS
    icon_top = y0 + 18 * SS
    icon_bot = y1 - footer_h
    icon_box = max(64 * SS, min((w_1x - 44) * SS, icon_bot - icon_top))
    icon_cy = (icon_top + icon_bot) // 2

    # Soft golden halo behind icon
    halo_r = int(icon_box * 0.46)
    d.ellipse([cx - halo_r, icon_cy - halo_r, cx + halo_r, icon_cy + halo_r], fill=(224, 188, 110, 56), outline=(194, 150, 62, 120), width=max(1, SS))

    if custom_medallion == "guild_seal":
        crest = Image.open(UE_LAYERS_DIR / "T_FF_Slide_GuildCrest.png").convert("RGBA")
        _fit_icon_center(c2, crest, cx, icon_cy, icon_box, icon_box)
    elif icon_src is not None:
        ic = _load_icon_rgba(icon_src, chroma_key=chroma_key)
        _fit_icon_center(c2, ic, cx, icon_cy, icon_box, icon_box)

    # Title lines
    f_title = fonts.get("bold", 19 if w_1x < 250 else 21)
    lines = _wrap_text(d, title, f_title, (w_1x - 28) * SS)
    ty = icon_bot + 6 * SS
    for line in lines[:2]:
        lh = _draw_centered_text(d, cx, ty, line, f_title, fill=INK_DARK, shadow=(255, 248, 224, 180), shadow_off=(SS, SS))
        ty += lh + 6 * SS

    if sub_label:
        f_sub = fonts.get("italic" if italic_sub else "regular", 15 if w_1x < 280 else 17)
        for line in _wrap_text(d, sub_label, f_sub, (w_1x - 32) * SS)[:2]:
            lh = _draw_centered_text(d, cx, ty + 2 * SS, line, f_sub, fill=INK_CRIMSON, shadow=(255, 248, 224, 160), shadow_off=(SS, SS))
            ty += lh + 4 * SS

    if badge_text:
        by1 = y1 - 16 * SS
        by0 = by1 - 30 * SS
        _draw_ironwood_plaque_box(c2, (x0 + 24 * SS, by0, x1 - 24 * SS, by1), badge_text, fonts.get("bold", 14))

    x, y, w, h = _crop_and_save_layer(c2, tex_name)
    return BeatSpec(slot_id, tex_name, x, y, w, h, start_sec, anim_dur, anim_style)


def _render_row_card_beat(
    fonts: FontKit,
    slot_id: str,
    tex_name: str,
    x_1x: int,
    y_1x: int,
    w_1x: int,
    h_1x: int,
    icon_src: Path | str | None,
    title: str,
    body: str,
    start_sec: float,
    anim_style: str = "SlideUp",
    anim_dur: float = 0.42,
    chroma_key: bool = False,
    custom_medallion: str | None = None,
) -> BeatSpec:
    """Render an illuminated horizontal offering / chronicle / counsel banner card."""
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    x0, y0 = x_1x * SS, y_1x * SS
    x1, y1 = (x_1x + w_1x) * SS, (y_1x + h_1x) * SS
    _draw_parchment_card_frame(c2, x0, y0, x1, y1)

    d = ImageDraw.Draw(c2)
    cy = (y0 + y1) // 2
    med_diam = (h_1x - 24) * SS
    icx = x0 + 18 * SS + med_diam // 2

    d.ellipse(
        [icx - med_diam // 2, cy - med_diam // 2, icx + med_diam // 2, cy + med_diam // 2],
        fill=(230, 206, 152, 160),
        outline=GOLD_DARK,
        width=2 * SS,
    )
    if custom_medallion == "laurel_crest":
        crest = Image.open(UE_LAYERS_DIR / "T_FF_Slide_GuildCrest.png").convert("RGBA")
        _fit_icon_center(c2, crest, icx, cy, int(med_diam * 0.90), int(med_diam * 0.90))
    elif icon_src is not None:
        ic = _load_icon_rgba(icon_src, chroma_key=chroma_key)
        _fit_icon_center(c2, ic, icx, cy, int(med_diam * 0.84), int(med_diam * 0.84))

    tx0 = icx + med_diam // 2 + 20 * SS
    max_tw = (x1 - 24 * SS) - tx0
    f_title = fonts.get("bold", 20 if w_1x > 600 else 19)
    f_body = fonts.get("regular", 17 if w_1x > 600 else 15)

    title_lines = _wrap_text(d, title, f_title, max_tw)[:1]
    body_lines = _wrap_text(d, body, f_body, max_tw)[:2]

    total_text_h = len(title_lines) * (24 * SS) + len(body_lines) * (21 * SS)
    cur_y = cy - total_text_h // 2
    for tl in title_lines:
        d.text((tx0 + SS, cur_y + SS), tl, font=f_title, fill=(255, 248, 224, 180))
        d.text((tx0, cur_y), tl, font=f_title, fill=INK_CRIMSON)
        cur_y += 26 * SS
    for bl in body_lines:
        d.text((tx0, cur_y), bl, font=f_body, fill=INK_DARK)
        cur_y += 22 * SS

    x, y, w, h = _crop_and_save_layer(c2, tex_name)
    return BeatSpec(slot_id, tex_name, x, y, w, h, start_sec, anim_dur, anim_style)


def _render_spire_blueprint_beat(
    fonts: FontKit,
    slot_id: str,
    tex_name: str,
    x_1x: int,
    y_1x: int,
    w_1x: int,
    h_1x: int,
    plate_filename: str,
    crop_box: tuple[int, int, int, int],
    caption: str,
    start_sec: float,
    anim_style: str = "SlideLeft",
    anim_dur: float = 0.48,
) -> BeatSpec:
    """Render an ornate framed architectural Spire blueprint illustration with ironwood caption."""
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    x0, y0 = x_1x * SS, y_1x * SS
    x1, y1 = (x_1x + w_1x) * SS, (y_1x + h_1x) * SS
    _draw_parchment_card_frame(c2, x0, y0, x1, y1)

    plate = Image.open(SPIRE_PLATES_DIR / plate_filename).convert("RGB").crop(crop_box)
    ap_x0, ap_y0 = x0 + 16 * SS, y0 + 16 * SS
    ap_x1, ap_y1 = x1 - 16 * SS, y1 - 68 * SS
    ap_w, ap_h = ap_x1 - ap_x0, ap_y1 - ap_y0

    # Fit plate inside blueprint aperture without distortion
    scale = min(ap_w / plate.width, ap_h / plate.height)
    nw = max(2, int(round(plate.width * scale)))
    nh = max(2, int(round(plate.height * scale)))
    resized = plate.resize((nw, nh), Image.Resampling.LANCZOS).convert("RGBA")

    # Feather edges gently into the warm parchment card background
    ay = np.linspace(-1.0, 1.0, nh, dtype=np.float32)[:, None]
    ax = np.linspace(-1.0, 1.0, nw, dtype=np.float32)[None, :]
    edge_mask = np.clip((1.0 - np.maximum(np.abs(ax), np.abs(ay))) / 0.10, 0.0, 1.0)
    r_arr = np.asarray(resized, dtype=np.uint8).copy()
    r_arr[:, :, 3] = np.clip(edge_mask * 255.0, 0, 255).astype(np.uint8)
    feathered = Image.fromarray(r_arr, mode="RGBA")
    c2.alpha_composite(feathered, (ap_x0 + (ap_w - nw) // 2, ap_y0 + (ap_h - nh) // 2))

    # Fine golden aperture inset line
    d = ImageDraw.Draw(c2)
    d.rectangle([ap_x0, ap_y0, ap_x1, ap_y1], outline=(168, 126, 56, 160), width=SS)

    _draw_ironwood_plaque_box(
        c2,
        (x0 + 20 * SS, y1 - 58 * SS, x1 - 20 * SS, y1 - 14 * SS),
        caption,
        fonts.get("bold", 16),
        fonts_kit=fonts,
        base_font_size_1x=16,
    )

    x, y, w, h = _crop_and_save_layer(c2, tex_name)
    return BeatSpec(slot_id, tex_name, x, y, w, h, start_sec, anim_dur, anim_style)


def _render_arrow_beat(
    slot_id: str,
    cx_1x: int,
    cy_1x: int,
    start_sec: float,
    anim_dur: float = 0.36,
) -> BeatSpec:
    # Arrow sprite is shared across slides so only one T_FF_Slide_GildedArrow.uasset is needed
    return BeatSpec(
        slot_id=slot_id,
        tex_name="T_FF_Slide_GildedArrow",
        x=cx_1x - 72,
        y=cy_1x - 36,
        w=144,
        h=72,
        start_sec=start_sec,
        anim_dur_sec=anim_dur,
        anim_style="WipeRight",
    )


def _build_all_slides(fonts: FontKit, shared: dict[str, str]) -> list[SlideSpec]:
    slides: list[SlideSpec] = []
    sid = 0

    def add_splash(phase: int, msg_asset: str, start_sec: float, dur: float, sub_banner: str, phase_pill: str, extra_stamp: tuple[str, float] | None = None, extra_ribbon: tuple[str, float] | None = None) -> None:
        nonlocal sid
        p_tag = f"P{phase}_S0"
        hero = shared["ascension_crest"] if phase == 5 else shared["guild_crest"]
        beats: list[BeatSpec] = [
            _render_plaque_beat(
                fonts,
                "top_banner",
                f"T_FF_Slide_{p_tag}_TopBanner",
                "THE ARCANE GUILD — FINAL PROCLAMATION" if phase == 5 else "THE ARCANE GUILD",
                54,
                0.00,
                "SlideDown",
                font_size_1x=28 if phase == 5 else 32,
                min_w_1x=600,
                max_w_1x=860,
                height_1x=62,
            ),
            _render_plaque_beat(
                fonts,
                "bottom_banner",
                f"T_FF_Slide_{p_tag}_BotBanner",
                sub_banner,
                634,
                0.35,
                "SlideUp",
                font_size_1x=23 if len(sub_banner) > 42 else 25,
                min_w_1x=680,
                max_w_1x=920,
                height_1x=60,
            ),
            _render_ribbon_beat(
                fonts,
                "phase_pill",
                f"T_FF_Slide_{p_tag}_PhasePill",
                phase_pill,
                640,
                576,
                0.65,
                "FadeIn",
                font_size_1x=18,
            ),
        ]
        if extra_stamp:
            beats.append(
                _render_wax_stamp_beat(
                    fonts,
                    "jest_stamp",
                    f"T_FF_Slide_{p_tag}_Stamp",
                    extra_stamp[0],
                    890,
                    485,
                    -6.0,
                    extra_stamp[1],
                    font_size_1x=20,
                )
            )
        if extra_ribbon:
            beats.append(
                _render_ribbon_beat(
                    fonts,
                    "gilded_ribbon",
                    f"T_FF_Slide_{p_tag}_Ribbon",
                    extra_ribbon[0],
                    640,
                    118,
                    extra_ribbon[1],
                    "ScalePop",
                    font_size_1x=19,
                )
            )
        slides.append(
            SlideSpec(
                slide_id=sid,
                class_name=f"UFFSlide_Phase{phase}_0_Splash",
                phase=phase,
                slide_idx=0,
                message_asset=msg_asset,
                start_sub_idx=0,
                slide_start_sec=start_sec,
                display_duration_sec=dur,
                hero_tex=hero,
                hero_x=435 if phase == 5 else 375,
                hero_y=144 if phase == 5 else 98,
                hero_w=410 if phase == 5 else 530,
                hero_h=410 if phase == 5 else 530,
                astrolabe_cx=640,
                astrolabe_cy=350 if phase == 5 else 360,
                astrolabe_alpha=0.68,
                show_guild_seal=True,
                beats=beats,
            )
        )
        sid += 1

    # ==================== PHASE 1 ====================
    add_splash(
        1,
        "MSG_PA_Phase1_Loading",
        0.00,
        3.89,
        "THE GREAT WORK — PROGRESS PROCLAMATION",
        "PHASE I  •  THE LOWER GALLERY",
    )

    # Phase 1 Slide 1: Shipment Ready (Sub 1 @ 3.89s, Sub 2 @ 8.67s -> offset 4.78s)
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase1_1_ShipmentReady",
            phase=1,
            slide_idx=1,
            message_asset="MSG_PA_Phase1_Loading",
            start_sub_idx=1,
            slide_start_sec=3.8946,
            display_duration_sec=10.50,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=955,
            astrolabe_cy=370,
            astrolabe_alpha=0.22,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P1_S1_Header", "TRIBUTE READY FOR ASCENSION!", "PHASE I: THE LOWER GALLERY"),
                _render_vertical_card_beat(
                    fonts,
                    "tribute_0",
                    "T_FF_Slide_P1_S1_Item0",
                    136,
                    158,
                    372,
                    422,
                    "assets/exports/tier02/icons/T_Icon_ClockworkFraming_512.png",
                    "Clockwork Framing",
                    "Phase I Spire Offering",
                    0.25,
                    "ScalePop",
                    badge_text="READY FOR ASCENSION",
                ),
                _render_arrow_beat("arrow", 602, 368, 4.55),
                _render_spire_blueprint_beat(
                    fonts,
                    "blueprint",
                    "T_FF_Slide_P1_S1_Blueprint",
                    696,
                    158,
                    508,
                    422,
                    "plate_spire_p1_gallery.png",
                    (110, 28, 1266, 740),
                    "CONSTRUCTING: LOWER GALLERY",
                    4.80,
                    "SlideLeft",
                ),
            ],
        )
    )
    sid += 1

    # Phase 1 Slide 2: Upcoming Arts (Sub 3 @ 14.39s, Sub 4 @ 20.91s)
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase1_2_Upcoming",
            phase=1,
            slide_idx=2,
            message_asset="MSG_PA_Phase1_Loading",
            start_sub_idx=3,
            slide_start_sec=14.3946,
            display_duration_sec=14.29,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=640,
            astrolabe_cy=385,
            astrolabe_alpha=0.18,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P1_S2_Header", "UPCOMING GUILD ARTS", "TIERS III & IV — STEAM & HIGH CLOCKWORK"),
                _render_ribbon_beat(fonts, "ribbon", "T_FF_Slide_P1_S2_Ribbon", "UNLOCKED WITHIN THE KEEP ONCE PHASE I IS SEALED", 640, 162, 0.55, "FadeIn", font_size_1x=18),
                _render_vertical_card_beat(fonts, "card_0", "T_FF_Slide_P1_S2_Card0", 76, 206, 264, 344, "assets/exports/tier03/icons/T_Icon_SteamBoiler_512.png", "Brass Steam Power", "Boilers & Turbines", 7.20, "SlideUp"),
                _render_vertical_card_beat(fonts, "card_1", "T_FF_Slide_P1_S2_Card1", 362, 206, 264, 344, "assets/exports/tier04/icons/T_Icon_ConjuredTimber_512.png", "Conjured Timber", "Automated Forestry", 9.65, "SlideUp"),
                _render_vertical_card_beat(fonts, "card_2", "T_FF_Slide_P1_S2_Card2", 648, 206, 264, 344, "assets/exports/tier04/icons/T_Icon_ClockworkCogitator_512.png", "Clockwork Cogitators", "Computing Matrices", 11.15, "SlideUp"),
                _render_vertical_card_beat(fonts, "card_3", "T_FF_Slide_P1_S2_Card3", 934, 206, 264, 344, None, "And Much More!", "Explore the Keep Grimoires", 12.80, "ScalePop", custom_medallion="guild_seal"),
            ],
        )
    )
    sid += 1

    # Phase 1 Slide 3: Next Objective (Sub 5 @ 28.68s, Sub 6 @ 33.62s, Sub 7 @ 39.78s)
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase1_3_NextObjective",
            phase=1,
            slide_idx=3,
            message_asset="MSG_PA_Phase1_Loading",
            start_sub_idx=5,
            slide_start_sec=28.6825,
            display_duration_sec=17.29,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=960,
            astrolabe_cy=365,
            astrolabe_alpha=0.22,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P1_S3_Header", "NEXT GRAND DUTY", "PHASE II: SANCTUM SCAFFOLDING"),
                _render_row_card_beat(fonts, "req_0", "T_FF_Slide_P1_S3_Req0", 76, 158, 464, 124, "assets/exports/tier02/icons/T_Icon_ClockworkFraming_512.png", "Clockwork Framing", "Forged Timber & Iron Chassis", 0.40, "SlideRight"),
                _render_row_card_beat(fonts, "req_1", "T_FF_Slide_P1_S3_Req1", 76, 298, 464, 124, "assets/exports/tier03/icons/T_Icon_SpireFramingTruss_512.png", "Spire Framing Truss", "Crucible-Steel Latticework", 1.10, "SlideRight"),
                _render_row_card_beat(fonts, "req_2", "T_FF_Slide_P1_S3_Req2", 76, 438, 464, 124, "assets/exports/tier04/icons/T_Icon_AstralAstrolabe_512.png", "Astral Astrolabe", "Celestial Brass Gyro-Instrument", 1.80, "SlideRight"),
                _render_arrow_beat("arrow", 624, 360, 4.94),
                _render_vertical_card_beat(fonts, "spire_dest", "T_FF_Slide_P1_S3_Spire", 714, 158, 486, 404, "assets/exports/tier02/icons/T_Icon_SpireOfAscension_Phase2_512.png", "SPIRE OF ASCENSION", "Deliver Offerings Skyward", 5.30, "ScalePop", badge_text="PHASE II OBJECTIVE"),
                _render_plaque_beat(fonts, "vow_plaque", "T_FF_Slide_P1_S3_Plaque", "CRAFT   •   AUTOMATE   •   EXPLORE   •   PROSPER", 632, 11.10, "SlideUp", font_size_1x=22),
            ],
        )
    )
    sid += 1

    # ==================== PHASE 2 ====================
    add_splash(
        2,
        "MSG_PA_Phase2_Loading",
        0.00,
        3.93,
        "THE GREAT WORK — PROGRESS PROCLAMATION",
        "PHASE II  •  SANCTUM SCAFFOLDING",
    )

    # Phase 2 Slide 1: Shipment Ready
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase2_1_ShipmentReady",
            phase=2,
            slide_idx=1,
            message_asset="MSG_PA_Phase2_Loading",
            start_sub_idx=1,
            slide_start_sec=3.9286,
            display_duration_sec=10.66,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=955,
            astrolabe_cy=370,
            astrolabe_alpha=0.22,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P2_S1_Header", "TRIBUTE READY FOR ASCENSION!", "PHASE II: SANCTUM SCAFFOLDING"),
                _render_row_card_beat(fonts, "req_0", "T_FF_Slide_P2_S1_Item0", 76, 158, 464, 124, "assets/exports/tier02/icons/T_Icon_ClockworkFraming_512.png", "Clockwork Framing", "Offering Sealed", 0.25, "ScalePop"),
                _render_row_card_beat(fonts, "req_1", "T_FF_Slide_P2_S1_Item1", 76, 298, 464, 124, "assets/exports/tier03/icons/T_Icon_SpireFramingTruss_512.png", "Spire Framing Truss", "Offering Sealed", 0.65, "ScalePop"),
                _render_row_card_beat(fonts, "req_2", "T_FF_Slide_P2_S1_Item2", 76, 438, 464, 124, "assets/exports/tier04/icons/T_Icon_AstralAstrolabe_512.png", "Astral Astrolabe", "Offering Sealed", 1.05, "ScalePop"),
                _render_arrow_beat("arrow", 620, 366, 4.55),
                _render_spire_blueprint_beat(
                    fonts,
                    "blueprint",
                    "T_FF_Slide_P2_S1_Blueprint",
                    702,
                    158,
                    502,
                    422,
                    "plate_spire_p2_sanctum.png",
                    (220, 14, 1156, 754),
                    "LOCKING IN: SANCTUM SCAFFOLDING",
                    4.75,
                    "SlideLeft",
                ),
            ],
        )
    )
    sid += 1

    # Phase 2 Slide 2: Upcoming Arts
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase2_2_Upcoming",
            phase=2,
            slide_idx=2,
            message_asset="MSG_PA_Phase2_Loading",
            start_sub_idx=3,
            slide_start_sec=14.5862,
            display_duration_sec=21.96,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=640,
            astrolabe_cy=385,
            astrolabe_alpha=0.18,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P2_S2_Header", "UPCOMING GUILD ARTS", "TIERS V & VI — ALCHEMY & AETHER-TECH"),
                _render_ribbon_beat(fonts, "ribbon", "T_FF_Slide_P2_S2_Ribbon", "REST ASSURED — YOU ARE NOT WHOLLY HOPELESS", 640, 162, 6.45, "FadeIn", font_size_1x=18),
                _render_vertical_card_beat(fonts, "card_0", "T_FF_Slide_P2_S2_Card0", 76, 206, 264, 344, "assets/exports/tier05/icons/T_Icon_DistillationAlembic_512.png", "Distilled Aether Spirits", "Alchemical Refining", 14.10, "SlideUp"),
                _render_vertical_card_beat(fonts, "card_1", "T_FF_Slide_P2_S2_Card1", 362, 206, 264, 344, "assets/exports/tier06/icons/T_Icon_MithrilBoiler_512.png", "Mithril Forging", "Pressurized Metallurgy", 16.75, "SlideUp"),
                _render_vertical_card_beat(fonts, "card_2", "T_FF_Slide_P2_S2_Card2", 648, 206, 264, 344, "assets/exports/tier06/icons/T_Icon_AetherWindSpire_512.png", "Aether Wind Spires", "High-Altitude Power", 18.60, "SlideUp"),
                _render_vertical_card_beat(fonts, "card_3", "T_FF_Slide_P2_S2_Card3", 934, 206, 264, 344, None, "And Much More!", "Grand Railways & Skiffs", 20.15, "ScalePop", custom_medallion="guild_seal"),
            ],
        )
    )
    sid += 1

    # Phase 2 Slide 3: Next Objective
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase2_3_NextObjective",
            phase=2,
            slide_idx=3,
            message_asset="MSG_PA_Phase2_Loading",
            start_sub_idx=6,
            slide_start_sec=36.5509,
            display_duration_sec=12.29,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=960,
            astrolabe_cy=365,
            astrolabe_alpha=0.22,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P2_S3_Header", "NEXT GRAND DUTY", "PHASE III: THE CITADEL CORE"),
                _render_row_card_beat(fonts, "req_0", "T_FF_Slide_P2_S3_Req0", 76, 158, 464, 124, "assets/exports/tier03/icons/T_Icon_SpireFramingTruss_512.png", "Spire Framing Truss", "Crucible-Steel Latticework", 0.35, "SlideRight"),
                _render_row_card_beat(fonts, "req_1", "T_FF_Slide_P2_S3_Req1", 76, 298, 464, 124, "assets/exports/tier06/icons/T_Icon_ClockworkDriveEngine_512.png", "Clockwork Drive Engine", "Twin-Piston Mithril Core", 0.90, "SlideRight"),
                _render_row_card_beat(fonts, "req_2", "T_FF_Slide_P2_S3_Req2", 76, 438, 464, 124, "assets/exports/tier06/icons/T_Icon_CelestialGyroscope_512.png", "Celestial Gyroscope", "Sun-Gold Astral Harmonizer", 1.45, "SlideRight"),
                _render_arrow_beat("arrow", 624, 360, 3.80),
                _render_vertical_card_beat(fonts, "spire_dest", "T_FF_Slide_P2_S3_Spire", 714, 158, 486, 404, "assets/exports/tier04/icons/T_Icon_SpireOfAscension_Phase3_512.png", "SPIRE OF ASCENSION", "Crown the Citadel Core", 4.15, "ScalePop", badge_text="PHASE III OBJECTIVE"),
                _render_plaque_beat(fonts, "faith_plaque", "T_FF_Slide_P2_S3_Plaque", "FOCUS ON OFFERINGS — MY FAITH SHALL DEEPEN", 632, 5.26, "SlideUp", font_size_1x=22),
            ],
        )
    )
    sid += 1

    # ==================== PHASE 3 ====================
    add_splash(
        3,
        "MSG_PA_Phase3_Loading",
        0.00,
        4.17,
        "THE GREAT WORK — PROGRESS PROCLAMATION",
        "PHASE III  •  THE CITADEL CORE",
    )

    # Phase 3 Slide 1: Shipment Ready
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase3_1_ShipmentReady",
            phase=3,
            slide_idx=1,
            message_asset="MSG_PA_Phase3_Loading",
            start_sub_idx=1,
            slide_start_sec=4.1690,
            display_duration_sec=10.38,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=955,
            astrolabe_cy=370,
            astrolabe_alpha=0.22,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P3_S1_Header", "TRIBUTE READY FOR ASCENSION!", "PHASE III: THE CITADEL CORE"),
                _render_row_card_beat(fonts, "req_0", "T_FF_Slide_P3_S1_Item0", 76, 158, 464, 124, "assets/exports/tier03/icons/T_Icon_SpireFramingTruss_512.png", "Spire Framing Truss", "Offering Sealed", 0.25, "ScalePop"),
                _render_row_card_beat(fonts, "req_1", "T_FF_Slide_P3_S1_Item1", 76, 298, 464, 124, "assets/exports/tier06/icons/T_Icon_ClockworkDriveEngine_512.png", "Clockwork Drive Engine", "Offering Sealed", 0.65, "ScalePop"),
                _render_row_card_beat(fonts, "req_2", "T_FF_Slide_P3_S1_Item2", 76, 438, 464, 124, "assets/exports/tier06/icons/T_Icon_CelestialGyroscope_512.png", "Celestial Gyroscope", "Offering Sealed", 1.05, "ScalePop"),
                _render_arrow_beat("arrow", 620, 366, 4.20),
                _render_spire_blueprint_beat(
                    fonts,
                    "blueprint",
                    "T_FF_Slide_P3_S1_Blueprint",
                    702,
                    158,
                    502,
                    422,
                    "plate_spire_p3_citadel.png",
                    (220, 14, 1156, 754),
                    "RAISING: THE CITADEL CORE",
                    4.45,
                    "SlideLeft",
                ),
            ],
        )
    )
    sid += 1

    # Phase 3 Slide 2: Upcoming Arts (Badger stamp @ 8.90s!)
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase3_2_Upcoming",
            phase=3,
            slide_idx=2,
            message_asset="MSG_PA_Phase3_Loading",
            start_sub_idx=3,
            slide_start_sec=14.5544,
            display_duration_sec=14.92,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=640,
            astrolabe_cy=385,
            astrolabe_alpha=0.18,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P3_S2_Header", "UPCOMING GUILD ARTS", "TIERS VII & VIII — PERUSE THE KEEP GRIMOIRES"),
                _render_vertical_card_beat(fonts, "card_0", "T_FF_Slide_P3_S2_Card0", 76, 178, 264, 348, "assets/exports/tier07/icons/T_Icon_SkySilverIngot_512.png", "Sky-Silver & Void-Shards", "High-Arcane Refining", 0.60, "SlideUp"),
                _render_vertical_card_beat(fonts, "card_1", "T_FF_Slide_P3_S2_Card1", 362, 178, 264, 348, "assets/exports/tier07/icons/T_Icon_ArcaneHoverCloak_512.png", "Arcane Hover Cloak", "Ley-Line Flight", 1.40, "SlideUp"),
                _render_vertical_card_beat(fonts, "card_2", "T_FF_Slide_P3_S2_Card2", 648, 178, 264, 348, "assets/exports/tier08/icons/T_Icon_ClockworkOwlFamiliar_512.png", "Clockwork Owl Familiars", "Aerial Couriers", 2.20, "SlideUp"),
                _render_vertical_card_beat(fonts, "card_3", "T_FF_Slide_P3_S2_Card3", 934, 178, 264, 348, "assets/exports/tier08/icons/T_Icon_ManaCoreReactor_512.png", "Mana Core Reactors", "Void-Shard Energy", 3.00, "SlideUp"),
                _render_wax_stamp_beat(fonts, "badger_stamp", "T_FF_Slide_P3_S2_Stamp", "CLEAR ENOUGH FOR A CONJURED BADGER!", 690, 588, -3.5, 8.90, font_size_1x=22),
            ],
        )
    )
    sid += 1

    # Phase 3 Slide 3: Next Objective (4 parts 2x2 grid -> Phase 4 Spire)
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase3_3_NextObjective",
            phase=3,
            slide_idx=3,
            message_asset="MSG_PA_Phase3_Loading",
            start_sub_idx=6,
            slide_start_sec=29.4696,
            display_duration_sec=10.46,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=960,
            astrolabe_cy=365,
            astrolabe_alpha=0.22,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P3_S3_Header", "NEXT GRAND DUTY", "PHASE IV: THE CELESTIAL CROWN"),
                _render_vertical_card_beat(fonts, "req_0", "T_FF_Slide_P3_S3_Req0", 76, 152, 224, 196, "assets/exports/tier08/icons/T_Icon_AetherFluxCore_512.png", "Aether Flux Core", None, 0.30, "ScalePop"),
                _render_vertical_card_beat(fonts, "req_1", "T_FF_Slide_P3_S3_Req1", 316, 152, 224, 196, "assets/exports/tier07/icons/T_Icon_AstralChronometerCore_512.png", "Astral Chronometer", None, 0.70, "ScalePop"),
                _render_vertical_card_beat(fonts, "req_2", "T_FF_Slide_P3_S3_Req2", 76, 360, 224, 196, "assets/exports/tier08/icons/T_Icon_StarfirePropulsionEngine_512.png", "Starfire Engine", None, 1.10, "ScalePop"),
                _render_vertical_card_beat(fonts, "req_3", "T_FF_Slide_P3_S3_Req3", 316, 360, 224, 196, "assets/exports/tier08/icons/T_Icon_CondensedStarCore_512.png", "Star-Matter Core", None, 1.50, "ScalePop"),
                _render_arrow_beat("arrow", 624, 360, 3.20),
                _render_vertical_card_beat(fonts, "spire_dest", "T_FF_Slide_P3_S3_Spire", 714, 158, 486, 408, "assets/exports/tier08/icons/T_Icon_SpireOfAscension_Phase4_512.png", "SPIRE OF ASCENSION", "Prepare Void-Shards & Astral Ore", 3.55, "ScalePop", badge_text="PHASE IV OBJECTIVE"),
                _render_plaque_beat(fonts, "chron_plaque", "T_FF_Slide_P3_S3_Plaque", "EDIFYING GUILD CHRONICLES FOLLOW...", 632, 5.50, "SlideUp", font_size_1x=22),
            ],
        )
    )
    sid += 1

    # Phase 3 Slide 4: Edifying Guild Chronicles (Sub 8, 9, 10, 11)
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase3_4_Chronicles",
            phase=3,
            slide_idx=4,
            message_asset="MSG_PA_Phase3_Loading",
            start_sub_idx=8,
            slide_start_sec=39.9303,
            display_duration_sec=19.61,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=640,
            astrolabe_cy=360,
            astrolabe_alpha=0.16,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P3_S4_Header", "EDIFYING GUILD CHRONICLES", "JOIN YOUR FELLOW APPRENTICES — EXCEED THE AVERAGE!"),
                _render_row_card_beat(fonts, "chron_0", "T_FF_Slide_P3_S4_Card0", 168, 156, 944, 130, None, "REALMWARD SALVATION", "Did you know the average apprentice succeeds in saving the realm?", 0.20, "SlideUp", custom_medallion="laurel_crest"),
                _render_row_card_beat(fonts, "chron_1", "T_FF_Slide_P3_S4_Card1", 168, 302, 944, 130, "assets/exports/tier03/icons/T_Icon_BrassValve_512.png", "CONDUIT PRESSURE", "Balances pipe pressure cleanly without flooding the workshop!", 4.20, "SlideUp"),
                _render_row_card_beat(fonts, "chron_2", "T_FF_Slide_P3_S4_Card2", 168, 448, 944, 130, "assets/exports/tier00/icons/T_Icon_HearthBurner_512.png", "MIDNIGHT TALLOW", "Burns midnight tallow out of pure devotion to humankind!", 9.25, "SlideUp"),
                _render_plaque_beat(fonts, "closing_plaque", "T_FF_Slide_P3_S4_Plaque", "TAKE HEART FROM YOUR PEERS — BEST OF LUCK IN PHASE IV", 632, 14.75, "FadeIn", font_size_1x=21),
            ],
        )
    )
    sid += 1

    # ==================== PHASE 4 ====================
    add_splash(
        4,
        "MSG_PA_Phase4_Loading",
        0.00,
        6.01,
        "APPRENTICE'S BLACKOUT & BURNOUT PROCLAMATION",
        "PHASE IV  •  THE CELESTIAL CROWN",
        extra_stamp=("— A LITTLE GUILD JEST —", 4.05),
    )

    # Phase 4 Slide 1: Shipment Ready
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase4_1_ShipmentReady",
            phase=4,
            slide_idx=1,
            message_asset="MSG_PA_Phase4_Loading",
            start_sub_idx=1,
            slide_start_sec=6.0125,
            display_duration_sec=10.58,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=955,
            astrolabe_cy=370,
            astrolabe_alpha=0.22,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P4_S1_Header", "TRIBUTE READY FOR ASCENSION!", "PHASE IV: THE CELESTIAL CROWN"),
                _render_vertical_card_beat(fonts, "req_0", "T_FF_Slide_P4_S1_Item0", 76, 158, 224, 204, "assets/exports/tier08/icons/T_Icon_AetherFluxCore_512.png", "Aether Flux Core", None, 0.25, "ScalePop"),
                _render_vertical_card_beat(fonts, "req_1", "T_FF_Slide_P4_S1_Item1", 316, 158, 224, 204, "assets/exports/tier07/icons/T_Icon_AstralChronometerCore_512.png", "Astral Chronometer", None, 0.55, "ScalePop"),
                _render_vertical_card_beat(fonts, "req_2", "T_FF_Slide_P4_S1_Item2", 76, 376, 224, 204, "assets/exports/tier08/icons/T_Icon_StarfirePropulsionEngine_512.png", "Starfire Engine", None, 0.85, "ScalePop"),
                _render_vertical_card_beat(fonts, "req_3", "T_FF_Slide_P4_S1_Item3", 316, 376, 224, 204, "assets/exports/tier08/icons/T_Icon_CondensedStarCore_512.png", "Star-Matter Core", None, 1.15, "ScalePop"),
                _render_arrow_beat("arrow", 620, 368, 5.40),
                _render_spire_blueprint_beat(
                    fonts,
                    "blueprint",
                    "T_FF_Slide_P4_S1_Blueprint",
                    702,
                    158,
                    502,
                    422,
                    "plate_spire_p4_crown.png",
                    (220, 14, 1156, 754),
                    "CROWNING: THE CELESTIAL CROWN",
                    5.65,
                    "SlideLeft",
                ),
            ],
        )
    )
    sid += 1

    # Phase 4 Slide 2: Upcoming Ascendant Arts (Tier 9 secrecy)
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase4_2_Upcoming",
            phase=4,
            slide_idx=2,
            message_asset="MSG_PA_Phase4_Loading",
            start_sub_idx=3,
            slide_start_sec=16.5909,
            display_duration_sec=11.71,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=640,
            astrolabe_cy=385,
            astrolabe_alpha=0.18,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P4_S2_Header", "UPCOMING ASCENDANT ARTS", "TIER IX — SOME LABORS BELONG TO GEARS & RUNES"),
                _render_ribbon_beat(fonts, "ribbon", "T_FF_Slide_P4_S2_Ribbon", "SECRETS BEYOND MORTAL WIT — TRUST MY COUNSEL & GUILD LAW", 640, 162, 0.45, "FadeIn", font_size_1x=18),
                _render_vertical_card_beat(fonts, "card_0", "T_FF_Slide_P4_S2_Card0", 76, 206, 264, 344, "assets/video/spire_plates/icon_t9_transmutation.png", "Arcane Transmutation", "\"Far above your station\"", 3.80, "SlideUp", chroma_key=True, italic_sub=True),
                _render_vertical_card_beat(fonts, "card_1", "T_FF_Slide_P4_S2_Card1", 362, 206, 264, 344, "assets/video/spire_plates/icon_t9_philosophers_stone.png", "Philosopher's Stone", "\"Do not inquire\"", 5.10, "SlideUp", chroma_key=True, italic_sub=True),
                _render_vertical_card_beat(fonts, "card_2", "T_FF_Slide_P4_S2_Card2", 648, 206, 264, 344, "assets/video/spire_plates/icon_t9_singularity_forge.png", "Singularity Forge", "\"Beyond mortal wit\"", 6.40, "SlideUp", chroma_key=True, italic_sub=True),
                _render_vertical_card_beat(fonts, "card_3", "T_FF_Slide_P4_S2_Card3", 934, 206, 264, 344, "assets/video/spire_plates/icon_t9_astral_gateway.png", "Astral Gateways", "\"Trust Guild law\"", 7.70, "SlideUp", chroma_key=True, italic_sub=True),
            ],
        )
    )
    sid += 1

    # Phase 4 Slide 3: Next Objective -> Phase 5 Final Ascension
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase4_3_NextObjective",
            phase=4,
            slide_idx=3,
            message_asset="MSG_PA_Phase4_Loading",
            start_sub_idx=5,
            slide_start_sec=28.3034,
            display_duration_sec=10.84,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=955,
            astrolabe_cy=370,
            astrolabe_alpha=0.22,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P4_S3_Header", "NEXT GRAND DUTY", "PHASE V: FINAL ASCENSION"),
                _render_vertical_card_beat(fonts, "req_0", "T_FF_Slide_P4_S3_Req0", 76, 152, 224, 196, "assets/exports/tier08/icons/T_Icon_CondensedStarCore_512.png", "Star-Matter Core", None, 0.35, "ScalePop"),
                _render_vertical_card_beat(fonts, "req_1", "T_FF_Slide_P4_S3_Req1", 316, 152, 224, 196, "assets/video/spire_plates/icon_t9_philosophers_stone.png", "Philosopher's Stone", None, 0.80, "ScalePop", chroma_key=True),
                _render_vertical_card_beat(fonts, "req_2", "T_FF_Slide_P4_S3_Req2", 76, 360, 224, 196, "assets/video/spire_plates/icon_t9_singularity_forge.png", "Void Singularity", None, 1.25, "ScalePop", chroma_key=True),
                _render_vertical_card_beat(fonts, "req_3", "T_FF_Slide_P4_S3_Req3", 316, 360, 224, 196, "assets/video/spire_plates/icon_t9_astral_gateway.png", "Reality Anchor", None, 1.70, "ScalePop", chroma_key=True),
                _render_arrow_beat("arrow", 620, 364, 3.50),
                _render_spire_blueprint_beat(
                    fonts,
                    "blueprint",
                    "T_FF_Slide_P4_S3_Blueprint",
                    702,
                    158,
                    502,
                    414,
                    "plate_spire_p5_ascension.png",
                    (220, 14, 1156, 754),
                    "PHASE V: FINAL ASCENSION",
                    3.85,
                    "ScalePop",
                ),
                _render_plaque_beat(fonts, "duty_plaque", "T_FF_Slide_P4_S3_Plaque", "ALL WILL BE WELL — PROVIDED YOU TEND YOUR DUTY", 632, 7.40, "SlideUp", font_size_1x=21),
            ],
        )
    )
    sid += 1

    # Phase 4 Slide 4: Master Aldric's Counsel (Sub 7, Sub 8)
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase4_4_Counsel",
            phase=4,
            slide_idx=4,
            message_asset="MSG_PA_Phase4_Loading",
            start_sub_idx=7,
            slide_start_sec=39.1418,
            display_duration_sec=10.15,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=640,
            astrolabe_cy=360,
            astrolabe_alpha=0.16,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P4_S4_Header", "MASTER ALDRIC'S COUNSEL", "HEED THESE PRECEPTS BEFORE THE FINAL RITE"),
                _render_row_card_beat(fonts, "counsel_0", "T_FF_Slide_P4_S4_Card0", 168, 160, 944, 134, "assets/exports/tier02/icons/T_Icon_IronGear_512.png", "HOLD STEADY!", "Keep your earlier Spire tribute lines flowing without pause.", 0.25, "SlideUp"),
                _render_row_card_beat(fonts, "counsel_1", "T_FF_Slide_P4_S4_Card1", 168, 312, 944, 134, "assets/exports/tier00/icons/T_Icon_ScholarsStudy_512.png", "DRAFT WITH FORESIGHT!", "Lay out your new Phase V workshops with care and grand forethought.", 4.75, "SlideUp"),
                _render_row_card_beat(fonts, "counsel_2", "T_FF_Slide_P4_S4_Card2", 168, 464, 944, 134, "assets/exports/tier07/icons/T_Icon_AstralChronometerCore_512.png", "THE ELEVENTH HOUR", "Never scramble at the last moment when the Magnum Opus comes due!", 6.75, "SlideUp"),
            ],
        )
    )
    sid += 1

    # ==================== PHASE 5 ====================
    add_splash(
        5,
        "MSG_PA_Phase5_Loading",
        0.00,
        6.93,
        "PHASE V  •  THE MAGNUM OPUS",
        "REALMWARD SALVATION CHARTER",
        extra_ribbon=("NEWLY GILDED ILLUMINATIONS", 3.35),
    )

    # Phase 5 Slide 1: Time to Marvel (Sub 1 @ 6.93s, Sub 2 @ 12.17s, stamp @ 9.20s!)
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase5_1_Marvel",
            phase=5,
            slide_idx=1,
            message_asset="MSG_PA_Phase5_Loading",
            start_sub_idx=1,
            slide_start_sec=6.9279,
            display_duration_sec=11.41,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=640,
            astrolabe_cy=360,
            astrolabe_alpha=0.18,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P5_S1_Header", "TIME TO MARVEL", "YOUR FINAL OFFERING TO THE SPIRE OF ASCENSION"),
                _render_vertical_card_beat(
                    fonts,
                    "marvel_0",
                    "T_FF_Slide_P5_S1_Card0",
                    136,
                    168,
                    470,
                    372,
                    "assets/exports/tier07/icons/T_Icon_ArchmageGrimoire_512.png",
                    "THE GRANDEST DEED",
                    "The pinnacle of all you have wrought.",
                    0.30,
                    "SlideUp",
                ),
                _render_vertical_card_beat(
                    fonts,
                    "marvel_1",
                    "T_FF_Slide_P5_S1_Card1",
                    674,
                    168,
                    470,
                    372,
                    "assets/video/spire_plates/icon_t9_philosophers_stone.png",
                    "ONE HEARTBEAT",
                    "Marvel at how far you have journeyed...",
                    5.25,
                    "SlideUp",
                    chroma_key=True,
                ),
                _render_wax_stamp_beat(fonts, "plenty_stamp", "T_FF_Slide_P5_S1_Stamp", "SPLENDID — THAT IS PLENTY.", 640, 614, -2.5, 9.20, font_size_1x=23),
            ],
        )
    )
    sid += 1

    # Phase 5 Slide 2: Finale (Sub 3 @ 18.34s, Sub 4 @ 21.50s, Sub 5 @ 27.11s)
    slides.append(
        SlideSpec(
            slide_id=sid,
            class_name="UFFSlide_Phase5_2_Finale",
            phase=5,
            slide_idx=2,
            message_asset="MSG_PA_Phase5_Loading",
            start_sub_idx=3,
            slide_start_sec=18.3352,
            display_duration_sec=14.19,
            hero_tex="",
            hero_x=0,
            hero_y=0,
            hero_w=0,
            hero_h=0,
            astrolabe_cx=640,
            astrolabe_cy=355,
            astrolabe_alpha=0.22,
            beats=[
                _render_header_beat(fonts, "T_FF_Slide_P5_S2_Header", "THE CHARTER CONCLUDES", "THE REALM SHALL SOON BE SAVED!"),
                _render_vertical_card_beat(
                    fonts,
                    "finale_0",
                    "T_FF_Slide_P5_S2_Card0",
                    136,
                    168,
                    470,
                    378,
                    "assets/video/spire_plates/icon_t9_transmutation.png",
                    "AUTOMATED TRANSMUTATION",
                    "Await Phase V completion — do NOT meddle.",
                    3.15,
                    "SlideUp",
                    chroma_key=True,
                ),
                _render_vertical_card_beat(
                    fonts,
                    "finale_1",
                    "T_FF_Slide_P5_S2_Card1",
                    674,
                    168,
                    470,
                    378,
                    "assets/exports/tier05/icons/T_Icon_PriorityCutOffLever_512.png",
                    "THROW THE LEVER!",
                    "Further counsel follows when the stars align.",
                    8.75,
                    "SlideUp",
                ),
                _render_plaque_beat(fonts, "final_plaque", "T_FF_Slide_P5_S2_Plaque", "REALMWARD SALVATION CHARTER — COMPLETE", 632, 10.20, "FadeIn", font_size_1x=22),
            ],
        )
    )
    sid += 1

    assert len(slides) == 21, f"Expected 21 slides, got {len(slides)}"
    return slides


def _write_ue_manifest(shared: dict[str, str], slides: list[SlideSpec]) -> None:
    tex_names: set[str] = set()
    for ue_path in shared.values():
        tex_names.add(ue_path.split("/")[-1].split(".")[0])
    for s in slides:
        for b in s.beats:
            tex_names.add(b.tex_name)

    icons = []
    for name in sorted(tex_names):
        icons.append(
            {
                "name": name,
                "dest_folder": "/FantisFactory/UI/Slides",
                "kind": "ui_clamp",
                "file": f"assets/video/spire_slides/ue_layers/{name}.png",
            }
        )

    manifest = {
        "icons": icons,
        "save_dirs": ["/FantisFactory/UI/Slides"],
    }
    UE_MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    UE_MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def _cpp_str(s: str) -> str:
    esc = s.replace("\\", "\\\\").replace('"', '\\"')
    return f'TEXT("{esc}")'


def _write_cpp_manifest(shared: dict[str, str], slides: list[SlideSpec]) -> None:
    lines: list[str] = [
        "// Auto-generated by tools/video/build_spire_slides.py — DO NOT EDIT BY HAND.",
        "// Defines all 21 Space Elevator (Spire of Ascension) animated slide compositions and VO beat timings.",
        "#pragma once",
        "",
        "#if !UE_SERVER",
        "",
        "enum class EFantisSlideAnimStyle : uint8",
        "{",
        "\tFadeIn = 0,",
        "\tSlideDown,",
        "\tSlideUp,",
        "\tSlideLeft,",
        "\tSlideRight,",
        "\tScalePop,",
        "\tStampSlam,",
        "\tWipeRight",
        "};",
        "",
        "struct FFantisSlideBeatSpec",
        "{",
        "\tconst TCHAR* TexturePath;",
        "\tfloat X;",
        "\tfloat Y;",
        "\tfloat W;",
        "\tfloat H;",
        "\tfloat StartTimeSec;",
        "\tfloat AnimDurationSec;",
        "\tEFantisSlideAnimStyle AnimStyle;",
        "};",
        "",
        "struct FFantisSpireSlideSpec",
        "{",
        "\tint32 SlideId;",
        "\tconst TCHAR* ClassName;",
        "\tconst TCHAR* HeroTexturePath;",
        "\tfloat HeroX;",
        "\tfloat HeroY;",
        "\tfloat HeroW;",
        "\tfloat HeroH;",
        "\tfloat AstrolabeCX;",
        "\tfloat AstrolabeCY;",
        "\tfloat AstrolabeAlpha;",
        "\tbool bShowGuildSeal;",
        "\tconst FFantisSlideBeatSpec* Beats;",
        "\tint32 NumBeats;",
        "};",
        "",
        "struct FFantisSlideSubtitleRoute",
        "{",
        "\tconst TCHAR* AssetName;",
        "\tint32 SubtitleIndex;",
        "\tint32 SlideId;",
        "\tbool bIsSlideStart;",
        "\tfloat SlideStartOffsetSec;",
        "};",
        "",
        "namespace FantisSpireSlidesManifest",
        "{",
        f"\tstatic constexpr const TCHAR* ParchmentTexturePath = {_cpp_str(shared['parchment'])};",
        f"\tstatic constexpr const TCHAR* AstrolabeOuterTexturePath = {_cpp_str(shared['astrolabe_outer'])};",
        f"\tstatic constexpr const TCHAR* AstrolabeInnerTexturePath = {_cpp_str(shared['astrolabe_inner'])};",
        f"\tstatic constexpr const TCHAR* GuildSealTexturePath = {_cpp_str(shared['guild_seal'])};",
        f"\tstatic constexpr const TCHAR* EmberMoteTexturePath = {_cpp_str(shared['ember_mote'])};",
        "",
    ]

    for s in slides:
        lines.append(f"\tstatic const FFantisSlideBeatSpec GSlideBeats_{s.slide_id}[] = {{")
        for b in s.beats:
            lines.append(
                f"\t\t{{ {_cpp_str(_ue_tex_path(b.tex_name))}, "
                f"{b.x}.0f, {b.y}.0f, {b.w}.0f, {b.h}.0f, "
                f"{b.start_sec:.4f}f, {b.anim_dur_sec:.4f}f, EFantisSlideAnimStyle::{b.anim_style} }},"
            )
        lines.append("\t};")
        lines.append("")

    lines.append("\tstatic const FFantisSpireSlideSpec GSlides[] = {")
    for s in slides:
        lines.append(
            f"\t\t{{ {s.slide_id}, {_cpp_str(s.class_name)}, {_cpp_str(s.hero_tex)}, "
            f"{s.hero_x}.0f, {s.hero_y}.0f, {s.hero_w}.0f, {s.hero_h}.0f, "
            f"{s.astrolabe_cx}.0f, {s.astrolabe_cy}.0f, {s.astrolabe_alpha:.3f}f, "
            f"{'true' if s.show_guild_seal else 'false'}, "
            f"GSlideBeats_{s.slide_id}, UE_ARRAY_COUNT(GSlideBeats_{s.slide_id}) }},"
        )
    lines.append("\t};")
    lines.append("")

    # Build explicit subtitle -> slide lookup routes across all 5 phases
    # Subtitle counts match FantisNarrativeManifestGenerated.inl strictly (8, 8, 12, 9, 6).
    sub_counts = {
        "MSG_PA_Phase1_Loading": 8,
        "MSG_PA_Phase2_Loading": 8,
        "MSG_PA_Phase3_Loading": 12,
        "MSG_PA_Phase4_Loading": 9,
        "MSG_PA_Phase5_Loading": 6,
    }
    by_msg: dict[str, list[SlideSpec]] = {}
    for s in slides:
        by_msg.setdefault(s.message_asset, []).append(s)

    lines.append("\tstatic const FFantisSlideSubtitleRoute GSubtitleRoutes[] = {")
    for msg_asset, total_subs in sub_counts.items():
        msg_slides = sorted(by_msg[msg_asset], key=lambda item: item.start_sub_idx)
        for sub_idx in range(total_subs):
            active = msg_slides[0]
            for cand in msg_slides:
                if cand.start_sub_idx <= sub_idx:
                    active = cand
            is_start = (sub_idx == active.start_sub_idx)
            lines.append(
                f"\t\t{{ {_cpp_str(msg_asset)}, {sub_idx}, {active.slide_id}, "
                f"{'true' if is_start else 'false'}, {active.slide_start_sec:.4f}f }},"
            )
    lines.append("\t};")
    lines.append("} // namespace FantisSpireSlidesManifest")
    lines.append("")
    lines.append("#endif // !UE_SERVER")

    CPP_MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    CPP_MANIFEST_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _compose_slide_preview(shared: dict[str, str], slide: SlideSpec) -> Image.Image:
    """Render a fully-revealed 1280x720 QA preview matching C++ runtime layer composition."""
    parchment_name = shared["parchment"].split("/")[-1].split(".")[0]
    outer_name = shared["astrolabe_outer"].split("/")[-1].split(".")[0]
    inner_name = shared["astrolabe_inner"].split("/")[-1].split(".")[0]
    seal_name = shared["guild_seal"].split("/")[-1].split(".")[0]
    mote_name = shared["ember_mote"].split("/")[-1].split(".")[0]

    bg = Image.open(UE_LAYERS_DIR / f"{parchment_name}.png").convert("RGBA")

    def paste_centered_tinted(tex_name: str, cx: int, cy: int, alpha_mul: float, angle_deg: float = 0.0) -> None:
        im = Image.open(UE_LAYERS_DIR / f"{tex_name}.png").convert("RGBA")
        if abs(angle_deg) > 0.1:
            im = im.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=False)
        r, g, b, a = im.split()
        a = a.point(lambda p: int(round(p * alpha_mul)))
        im = Image.merge("RGBA", (r, g, b, a))
        bg.alpha_composite(im, (cx - im.width // 2, cy - im.height // 2))

    paste_centered_tinted(outer_name, slide.astrolabe_cx, slide.astrolabe_cy, slide.astrolabe_alpha, 14.0)
    paste_centered_tinted(inner_name, slide.astrolabe_cx, slide.astrolabe_cy, slide.astrolabe_alpha * 0.85, -22.0)

    # Subtle preview ember motes
    mote = Image.open(UE_LAYERS_DIR / f"{mote_name}.png").convert("RGBA")
    rng = np.random.default_rng(100 + slide.slide_id)
    for _ in range(14):
        mx = int(rng.integers(80, VIRTUAL_W - 80))
        my = int(rng.integers(90, VIRTUAL_H - 90))
        ms = int(rng.integers(10, 22))
        m_res = mote.resize((ms, ms), Image.Resampling.LANCZOS)
        r, g, b, a = m_res.split()
        a = a.point(lambda p: int(round(p * 0.65)))
        bg.alpha_composite(Image.merge("RGBA", (r, g, b, a)), (mx - ms // 2, my - ms // 2))

    if slide.hero_tex:
        hname = slide.hero_tex.split("/")[-1].split(".")[0]
        him = Image.open(UE_LAYERS_DIR / f"{hname}.png").convert("RGBA").resize((slide.hero_w, slide.hero_h), Image.Resampling.LANCZOS)
        bg.alpha_composite(him, (slide.hero_x, slide.hero_y))

    for b in slide.beats:
        bim = Image.open(UE_LAYERS_DIR / f"{b.tex_name}.png").convert("RGBA")
        if bim.size != (b.w, b.h):
            bim = bim.resize((b.w, b.h), Image.Resampling.LANCZOS)
        bg.alpha_composite(bim, (b.x, b.y))

    if slide.show_guild_seal:
        seal = Image.open(UE_LAYERS_DIR / f"{seal_name}.png").convert("RGBA").resize((114, 114), Image.Resampling.LANCZOS)
        bg.alpha_composite(seal, (34, 576))

    return bg.convert("RGB")


def _render_phase_qa_sheets(fonts: FontKit, shared: dict[str, str], slides: list[SlideSpec]) -> list[Path]:
    out_paths: list[Path] = []
    f_label = find_font(FONT_SERIF_BOLD_PATHS, 22)
    f_sub = find_font(FONT_SERIF_REG_PATHS, 16)

    for phase in range(1, 6):
        pslides = [s for s in slides if s.phase == phase]
        cols = 2 if len(pslides) > 2 else len(pslides)
        rows = (len(pslides) + cols - 1) // cols
        cell_w, cell_h = 960, 540
        pad = 24
        hdr_h = 56
        sheet_w = pad + cols * (cell_w + pad)
        sheet_h = pad + rows * (cell_h + hdr_h + pad)
        sheet = Image.new("RGB", (sheet_w, sheet_h), (24, 26, 32))
        d = ImageDraw.Draw(sheet)

        for idx, s in enumerate(pslides):
            r = idx // cols
            c = idx % cols
            x0 = pad + c * (cell_w + pad)
            y0 = pad + r * (cell_h + hdr_h + pad)
            preview = _compose_slide_preview(shared, s).resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            d.rectangle([x0 - 2, y0 + hdr_h - 2, x0 + cell_w + 2, y0 + hdr_h + cell_h + 2], outline=(188, 146, 62), width=2)
            sheet.paste(preview, (x0, y0 + hdr_h))

            title = f"Phase {s.phase} • Slide {s.slide_idx} ({s.class_name}) | start={s.slide_start_sec:.2f}s dur={s.display_duration_sec:.2f}s"
            d.text((x0 + 4, y0 + 6), title, font=f_label, fill=(246, 226, 168))
            beats_desc = "  |  ".join(f"{b.slot_id}@{b.start_sec:.2f}s({b.anim_style})" for b in s.beats)
            d.text((x0 + 4, y0 + 32), beats_desc[:115], font=f_sub, fill=(182, 192, 206))

        out_path = OUT_ROOT / f"QA_Phase{phase}_Slides.png"
        sheet.save(out_path, "PNG")
        out_paths.append(out_path)
    return out_paths


def main() -> int:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    UE_LAYERS_DIR.mkdir(parents=True, exist_ok=True)
    for stale in UE_LAYERS_DIR.glob("*.png"):
        stale.unlink()

    crest_plate = Image.open(INTRO_PLATES_DIR / "plate_01_crest.png").convert("RGB")
    fonts = FontKit()
    shared = _make_shared_assets(crest_plate)
    slides = _build_all_slides(fonts, shared)
    _write_ue_manifest(shared, slides)
    _write_cpp_manifest(shared, slides)
    qa_paths = _render_phase_qa_sheets(fonts, shared, slides)

    png_count = len(list(UE_LAYERS_DIR.glob("*.png")))
    total_kb = sum(p.stat().st_size for p in UE_LAYERS_DIR.glob("*.png")) // 1024
    print(f"Generated {png_count} UI slide sprites ({total_kb} KB PNGs) -> {UE_LAYERS_DIR}")
    print(f"Generated UE manifest -> {UE_MANIFEST_PATH}")
    print(f"Generated C++ manifest -> {CPP_MANIFEST_PATH}")
    for qp in qa_paths:
        print(f"QA sheet -> {qp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
