#!/usr/bin/env python3
"""
Generate animated medieval parchment Space Elevator ("Spire of Ascension")
slideshow layers, UE5 import manifest, C++ slide layout manifest, and 5 QA
contact sheets matching Master Aldric's Phases 1-5 voiceovers and Mode A
Nano Banana 3 illuminated parchment plates.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
sys.path.insert(0, str(REPO_ROOT / "tools" / "video"))

from generate_sender_logo_textures import remove_chroma_green  # noqa: E402
from build_intro_video import find_font, make_parchment_canvas  # noqa: E402

INTRO_PLATES_DIR = REPO_ROOT / "assets" / "video" / "intro_plates"
SPIRE_PLATES_DIR = REPO_ROOT / "assets" / "video" / "spire_plates"
VO_MANIFEST_PATH = REPO_ROOT / "assets" / "audio" / "ada_vo" / "ada_vo_manifest.json"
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
IRONWOOD_BG = (30, 21, 15, 244)
CREAM_GOLD = (248, 230, 182, 255)
CREAM_SOFT = (232, 208, 154, 255)
PARCHMENT_CARD = (246, 235, 208, 242)
STAMP_RED = (118, 24, 24, 248)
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
    hero_tex: str  # Empty if none; 1280x720 for Mode A backdrop; 530x530 for Guild Crest splash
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
    return f"/FantisFactoryIcons/UI/Slides/{tex_name}.{tex_name}"


def _find_mode_a_plate(phase: int, slide_idx: int) -> Path | None:
    matches = sorted(SPIRE_PLATES_DIR.glob(f"plate_spire_p{phase}_s{slide_idx}_*.png"))
    if not matches:
        return None
    if len(matches) > 1:
        raise RuntimeError(f"Multiple Mode A plates matched p{phase}_s{slide_idx}: {[p.name for p in matches]}")
    return matches[0]


def _prepare_mode_a_backdrop(phase: int, slide_idx: int) -> str | None:
    src = _find_mode_a_plate(phase, slide_idx)
    if src is None:
        return None
    tex_name = f"T_FF_Slide_P{phase}_S{slide_idx}_Backdrop"
    with Image.open(src) as im:
        rgb = im.convert("RGB")
        if rgb.size != (VIRTUAL_W, VIRTUAL_H):
            rgb = rgb.resize((VIRTUAL_W, VIRTUAL_H), Image.Resampling.LANCZOS)
        UE_LAYERS_DIR.mkdir(parents=True, exist_ok=True)
        rgb.save(UE_LAYERS_DIR / f"{tex_name}.png", "PNG")
    return _ue_tex_path(tex_name)


def _load_vo_phase_timings() -> dict[str, tuple[float, list[float]]]:
    data = json.loads(VO_MANIFEST_PATH.read_text(encoding="utf-8"))
    out: dict[str, tuple[float, list[float]]] = {}
    for msg in data.get("messages", []):
        name = msg.get("assetName", "")
        if name.startswith("MSG_PA_Phase") and name.endswith("_Loading"):
            offs = [float(s["audioOffsetSec"]) for s in msg.get("subtitles", [])]
            out[name] = (float(msg["totalDurationSec"]), offs)
    expected = {
        "MSG_PA_Phase1_Loading": 8,
        "MSG_PA_Phase2_Loading": 8,
        "MSG_PA_Phase3_Loading": 12,
        "MSG_PA_Phase4_Loading": 9,
        "MSG_PA_Phase5_Loading": 6,
    }
    for name, cnt in expected.items():
        if name not in out:
            raise KeyError(f"Missing {name} in {VO_MANIFEST_PATH}")
        if len(out[name][1]) != cnt:
            raise RuntimeError(f"{name}: expected {cnt} subtitles, got {len(out[name][1])}")
    return out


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


def _fit_single_line_font(
    draw: ImageDraw.ImageDraw,
    fonts: FontKit,
    style: str,
    text: str,
    max_w_2x: int,
    start_size_1x: int,
    min_size_1x: int = 11,
) -> ImageFont.FreeTypeFont:
    for sz in range(start_size_1x, min_size_1x - 1, -1):
        cand = fonts.get(style, sz)
        bbox = draw.textbbox((0, 0), text, font=cand)
        if (bbox[2] - bbox[0]) <= max_w_2x:
            return cand
    return fonts.get(style, min_size_1x)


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
    rad = 9 * SS
    draw.rounded_rectangle([x0 + 3 * SS, y0 + 4 * SS, x1 + 3 * SS, y1 + 4 * SS], radius=rad, fill=(12, 8, 5, 130))
    draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=IRONWOOD_BG)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=GOLD_BRIGHT, width=2 * SS)
    draw.rounded_rectangle([x0 + 5 * SS, y0 + 5 * SS, x1 - 5 * SS, y1 - 5 * SS], radius=max(2, rad - 3 * SS), outline=(164, 124, 52, 210), width=max(1, SS))

    cy = (y0 + y1) // 2
    dia_off = 18 * SS
    _draw_diamond(draw, x0 + dia_off, cy, 5 * SS, GOLD_BRIGHT, (74, 50, 18, 255))
    _draw_diamond(draw, x1 - dia_off, cy, 5 * SS, GOLD_BRIGHT, (74, 50, 18, 255))

    max_inner_w = (x1 - x0) - (dia_off * 2 + 26 * SS)
    chosen_font = font
    if fonts_kit is not None and base_font_size_1x is not None:
        chosen_font = _fit_single_line_font(draw, fonts_kit, "bold", label, max_inner_w, base_font_size_1x, min_size_1x=11)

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
    """Build shared parchment, rotating rings, ember motes, seal, arrow, and Guild Crest."""
    shared_paths: dict[str, str] = {}

    # 1. Parchment Canvas (1280x720 RGB)
    parchment_full = make_parchment_canvas(crest_plate)
    y_lin = np.linspace(-1.0, 1.0, 1080, dtype=np.float32)[:, None]
    x_lin = np.linspace(-1.0, 1.0, 1920, dtype=np.float32)[None, :]
    r2 = (x_lin * x_lin) * 0.90 + (y_lin * y_lin) * 1.05
    vig = 1.0 - 0.22 * np.clip((r2 - 0.42) / 1.15, 0.0, 1.0) ** 1.35
    parchment_arr = np.clip(np.asarray(parchment_full, dtype=np.float32) * vig[:, :, None], 0, 255).astype(np.uint8)
    parchment_1x = Image.fromarray(parchment_arr, mode="RGB").resize((VIRTUAL_W, VIRTUAL_H), Image.Resampling.LANCZOS)
    p_canvas_name = "T_FF_Slide_ParchmentCanvas"
    parchment_1x.save(UE_LAYERS_DIR / f"{p_canvas_name}.png", "PNG")
    shared_paths["parchment"] = _ue_tex_path(p_canvas_name)

    # 2. Rotating Astrolabe Outer (640x640 RGBA) & Inner (440x440 RGBA)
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

    # 3. Arcane Guild Wax Seal (192x192 RGBA)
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

    # 5. Guild Crest Circular Feathered Cutout (640x640 RGBA for P1-P3 splash slides)
    crest_crop = crest_plate.crop((520, 85, 1400, 965)).resize((640, 640), Image.Resampling.LANCZOS).convert("RGBA")
    cy_grid, cx_grid = np.mgrid[0:640, 0:640].astype(np.float32)
    dr = np.sqrt(((cx_grid - 320.0) / 306.0) ** 2 + ((cy_grid - 320.0) / 306.0) ** 2)
    crest_alpha = np.clip(1.0 - (dr - 0.78) / 0.18, 0.0, 1.0) ** 1.5
    c_arr = np.asarray(crest_crop, dtype=np.uint8).copy()
    c_arr[:, :, 3] = np.clip(crest_alpha * 255.0, 0, 255).astype(np.uint8)
    crest_name = "T_FF_Slide_GuildCrest"
    Image.fromarray(c_arr, mode="RGBA").save(UE_LAYERS_DIR / f"{crest_name}.png", "PNG")
    shared_paths["guild_crest"] = _ue_tex_path(crest_name)

    # 6. Ornate Gilded Brass Arrow (144x72 RGBA)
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
    compact_for_ribbon: bool = False,
) -> BeatSpec:
    """Render top banner strictly inside y=0..112 (above Mode A y=128 plate border)."""
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(c2)
    cx = (VIRTUAL_W * SS) // 2

    if compact_for_ribbon:
        box_top, box_bot = 8 * SS, 50 * SS
        sub_y = 54 * SS
        line_y = 65 * SS
        title_sz, sub_sz = 24, 16
    else:
        box_top, box_bot = 10 * SS, 62 * SS
        sub_y = 70 * SS
        line_y = 82 * SS
        title_sz, sub_sz = 28, 18

    f_title = _fit_single_line_font(draw, fonts, "bold", title, 920 * SS, title_sz, min_size_1x=18)
    bbox = draw.textbbox((0, 0), title, font=f_title)
    pw = max(580 * SS, min(1040 * SS, (bbox[2] - bbox[0]) + 130 * SS))
    _draw_ironwood_plaque_box(c2, (cx - pw // 2, box_top, cx + pw // 2, box_bot), title, f_title)

    f_sub = _fit_single_line_font(draw, fonts, "bold", subtitle, 860 * SS, sub_sz, min_size_1x=13)
    sbbox = draw.textbbox((0, 0), subtitle, font=f_sub)
    sw = sbbox[2] - sbbox[0]
    _draw_centered_text(
        draw,
        cx,
        sub_y,
        subtitle,
        f_sub,
        fill=INK_CRIMSON,
        shadow=(252, 240, 212, 235),
        shadow_off=(SS, SS),
    )
    half_gap = sw // 2 + 16 * SS
    line_outer = min(560 * SS, max(half_gap + 75 * SS, 380 * SS))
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
    font_size_1x: int = 21,
    min_w_1x: int = 580,
    max_w_1x: int = 920,
    height_1x: int = 50,
    center_x_1x: int = VIRTUAL_W // 2,
) -> BeatSpec:
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(c2)
    f = _fit_single_line_font(draw, fonts, "bold", text, (max_w_1x - 96) * SS, font_size_1x, min_size_1x=13)
    bbox = draw.textbbox((0, 0), text, font=f)
    pw = max(min_w_1x * SS, min(max_w_1x * SS, (bbox[2] - bbox[0]) + 100 * SS))
    cx = center_x_1x * SS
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
    font_size_1x: int = 17,
    height_1x: int = 34,
    max_w_1x: int = 860,
) -> BeatSpec:
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(c2)
    f = _fit_single_line_font(draw, fonts, "bold", text, (max_w_1x - 84) * SS, font_size_1x, min_size_1x=12)
    bbox = draw.textbbox((0, 0), text, font=f)
    pw = min(max_w_1x * SS, (bbox[2] - bbox[0]) + 86 * SS)
    ph = height_1x * SS
    cx, cy = cx_1x * SS, cy_1x * SS
    x0, y0, x1, y1 = cx - pw // 2, cy - ph // 2, cx + pw // 2, cy + ph // 2

    draw.rounded_rectangle([x0 + 2 * SS, y0 + 2 * SS, x1 + 2 * SS, y1 + 2 * SS], radius=8 * SS, fill=(14, 9, 4, 90))
    draw.rounded_rectangle([x0, y0, x1, y1], radius=8 * SS, fill=(244, 228, 190, 246), outline=GOLD_DARK, width=2 * SS)
    draw.rounded_rectangle([x0 + 4 * SS, y0 + 4 * SS, x1 - 4 * SS, y1 - 4 * SS], radius=5 * SS, outline=GOLD_BRIGHT, width=SS)
    _draw_diamond(draw, x0 + 18 * SS, cy, 4 * SS, INK_CRIMSON, GOLD_DARK)
    _draw_diamond(draw, x1 - 18 * SS, cy, 4 * SS, INK_CRIMSON, GOLD_DARK)
    th = bbox[3] - bbox[1]
    _draw_centered_text(
        draw,
        cx,
        cy - th // 2 - SS,
        text,
        f,
        fill=INK_DARK,
        shadow=(255, 248, 224, 200),
        shadow_off=(SS, SS),
    )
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
    font_size_1x: int = 19,
) -> BeatSpec:
    """Render an angled crimson-and-gold wax-ribbon seal stamp on transparent canvas."""
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    tmp_draw = ImageDraw.Draw(c2)
    f = _fit_single_line_font(tmp_draw, fonts, "bold", text, 760 * SS, font_size_1x, min_size_1x=14)
    bbox = tmp_draw.textbbox((0, 0), text, font=f)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    bw = tw + 80 * SS
    bh = max(42 * SS, th + 24 * SS)
    pad = 20 * SS
    stamp = Image.new("RGBA", (bw + pad * 2, bh + pad * 2), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stamp)
    x0, y0, x1, y1 = pad, pad, pad + bw, pad + bh
    rad = 8 * SS
    sd.rounded_rectangle([x0 + 3 * SS, y0 + 4 * SS, x1 + 3 * SS, y1 + 4 * SS], radius=rad, fill=(10, 4, 4, 150))
    sd.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=STAMP_RED)
    sd.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=GOLD_BRIGHT, width=3 * SS)
    sd.rounded_rectangle([x0 + 5 * SS, y0 + 5 * SS, x1 - 5 * SS, y1 - 5 * SS], radius=5 * SS, outline=(242, 206, 118, 215), width=SS)
    cy_s = (y0 + y1) // 2
    _draw_diamond(sd, x0 + 17 * SS, cy_s, 5 * SS, GOLD_BRIGHT, (56, 12, 12, 255))
    _draw_diamond(sd, x1 - 17 * SS, cy_s, 5 * SS, GOLD_BRIGHT, (56, 12, 12, 255))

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
    rad = 10 * SS
    d.rounded_rectangle([x0 + 3 * SS, y0 + 4 * SS, x1 + 3 * SS, y1 + 4 * SS], radius=rad, fill=(18, 11, 6, 125))
    d.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=PARCHMENT_CARD)
    d.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=(78, 54, 30, 238), width=2 * SS)
    inner_col = INK_CRIMSON if accent_crimson else GOLD_BRIGHT
    d.rounded_rectangle([x0 + 5 * SS, y0 + 5 * SS, x1 - 5 * SS, y1 - 5 * SS], radius=max(2, rad - 3 * SS), outline=inner_col, width=max(1, SS))
    for cx, cy in ((x0 + 11 * SS, y0 + 11 * SS), (x1 - 11 * SS, y0 + 11 * SS), (x0 + 11 * SS, y1 - 11 * SS), (x1 - 11 * SS, y1 - 11 * SS)):
        _draw_diamond(d, cx, cy, 3 * SS, GOLD_BRIGHT, (78, 54, 30, 230))


def _render_mode_a_card_beat(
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
    italic_body: bool = False,
) -> BeatSpec:
    """Render an illuminated horizontal callout card scaled gracefully to the bottom rail (h=56..100px)."""
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    x0, y0 = x_1x * SS, y_1x * SS
    x1, y1 = (x_1x + w_1x) * SS, (y_1x + h_1x) * SS
    _draw_parchment_card_frame(c2, x0, y0, x1, y1)

    d = ImageDraw.Draw(c2)
    cy = (y0 + y1) // 2

    has_medallion = (icon_src is not None) or (custom_medallion is not None)
    if has_medallion:
        med_diam_1x = max(36, min(h_1x - 12, 60))
        med_diam = med_diam_1x * SS
        icx = x0 + 14 * SS + med_diam // 2
        d.ellipse(
            [icx - med_diam // 2, cy - med_diam // 2, icx + med_diam // 2, cy + med_diam // 2],
            fill=(230, 206, 152, 185),
            outline=GOLD_DARK,
            width=2 * SS,
        )
        if custom_medallion == "guild_seal":
            crest = Image.open(UE_LAYERS_DIR / "T_FF_Slide_GuildCrest.png").convert("RGBA")
            _fit_icon_center(c2, crest, icx, cy, int(med_diam * 0.90), int(med_diam * 0.90))
        elif icon_src is not None:
            ic = _load_icon_rgba(icon_src, chroma_key=chroma_key)
            _fit_icon_center(c2, ic, icx, cy, int(med_diam * 0.86), int(med_diam * 0.86))
        tx0 = icx + med_diam // 2 + 12 * SS
    else:
        tx0 = x0 + 14 * SS

    max_tw = (x1 - 12 * SS) - tx0
    base_title_sz = 19 if h_1x >= 90 else (16 if h_1x >= 68 else 15)
    f_title = _fit_single_line_font(d, fonts, "bold", title, max_tw, base_title_sz, min_size_1x=11)

    body_style = "italic" if italic_body else "regular"
    base_body_sz = 15 if h_1x >= 90 else (14 if h_1x >= 68 else 13)
    max_body_lines = 2 if h_1x >= 68 else 1
    chosen_f_body = fonts.get(body_style, base_body_sz)
    body_lines: list[str] = []
    if max_body_lines == 1:
        chosen_f_body = _fit_single_line_font(d, fonts, body_style, body, max_tw, base_body_sz, min_size_1x=10)
        body_lines = [body]
    else:
        for sz in range(base_body_sz, 10, -1):
            cand = fonts.get(body_style, sz)
            wrapped = _wrap_text(d, body, cand, max_tw)
            if len(wrapped) <= 2:
                chosen_f_body = cand
                body_lines = wrapped
                break
        if not body_lines:
            chosen_f_body = fonts.get(body_style, 11)
            body_lines = _wrap_text(d, body, chosen_f_body, max_tw)[:2]

    tb = d.textbbox((0, 0), title, font=f_title)
    th = tb[3] - tb[1]
    bh_list = [d.textbbox((0, 0), bl, font=chosen_f_body) for bl in body_lines]
    bh_each = max((b[3] - b[1]) for b in bh_list) if bh_list else 0
    title_gap = 6 * SS if h_1x >= 68 else 4 * SS
    line_gap = 4 * SS
    total_h = th + title_gap + len(body_lines) * bh_each + max(0, len(body_lines) - 1) * line_gap
    cur_y = cy - total_h // 2

    d.text((tx0 + SS, cur_y - tb[1] + SS), title, font=f_title, fill=(255, 248, 224, 180))
    d.text((tx0, cur_y - tb[1]), title, font=f_title, fill=INK_CRIMSON)
    cur_y += th + title_gap
    for bl, bb in zip(body_lines, bh_list):
        d.text((tx0, cur_y - bb[1]), bl, font=chosen_f_body, fill=INK_DARK)
        cur_y += bh_each + line_gap

    x, y, w, h = _crop_and_save_layer(c2, tex_name)
    return BeatSpec(slot_id, tex_name, x, y, w, h, start_sec, anim_dur, anim_style)


def _render_mode_a_strip_beat(
    fonts: FontKit,
    slot_id: str,
    tex_name: str,
    x_1x: int,
    y_1x: int,
    w_1x: int,
    h_1x: int,
    icon_src: Path | str | None,
    headline: str,
    sub_text: str | None,
    start_sec: float,
    anim_style: str = "SlideLeft",
    anim_dur: float = 0.48,
) -> BeatSpec:
    """Render an ironwood-and-gold destination strip for Mode A blueprint/spire callouts."""
    c2 = Image.new("RGBA", (VIRTUAL_W * SS, VIRTUAL_H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(c2)
    x0, y0 = x_1x * SS, y_1x * SS
    x1, y1 = (x_1x + w_1x) * SS, (y_1x + h_1x) * SS
    cy = (y0 + y1) // 2
    rad = 9 * SS

    d.rounded_rectangle([x0 + 3 * SS, y0 + 4 * SS, x1 + 3 * SS, y1 + 4 * SS], radius=rad, fill=(12, 8, 5, 130))
    d.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=IRONWOOD_BG)
    d.rounded_rectangle([x0, y0, x1, y1], radius=rad, outline=GOLD_BRIGHT, width=2 * SS)
    d.rounded_rectangle([x0 + 5 * SS, y0 + 5 * SS, x1 - 5 * SS, y1 - 5 * SS], radius=max(2, rad - 3 * SS), outline=(164, 124, 52, 210), width=max(1, SS))

    _draw_diamond(d, x1 - 16 * SS, cy, 4 * SS, GOLD_BRIGHT, (74, 50, 18, 255))

    if icon_src is not None:
        med_diam = max(34, min(h_1x - 10, 68)) * SS
        icx = x0 + 16 * SS + med_diam // 2
        d.ellipse([icx - med_diam // 2, cy - med_diam // 2, icx + med_diam // 2, cy + med_diam // 2], fill=(56, 40, 24, 220), outline=GOLD_BRIGHT, width=2 * SS)
        ic = _load_icon_rgba(icon_src, chroma_key=False)
        _fit_icon_center(c2, ic, icx, cy, int(med_diam * 0.88), int(med_diam * 0.88))
        tx0 = icx + med_diam // 2 + 14 * SS
    else:
        _draw_diamond(d, x0 + 16 * SS, cy, 4 * SS, GOLD_BRIGHT, (74, 50, 18, 255))
        tx0 = x0 + 30 * SS

    max_tw = (x1 - 28 * SS) - tx0
    if h_1x >= 76 and sub_text:
        f_head = _fit_single_line_font(d, fonts, "bold", headline, max_tw, 19, min_size_1x=13)
        f_sub = _fit_single_line_font(d, fonts, "regular", sub_text, max_tw, 15, min_size_1x=11)
        hb = d.textbbox((0, 0), headline, font=f_head)
        sb = d.textbbox((0, 0), sub_text, font=f_sub)
        hh, sh = hb[3] - hb[1], sb[3] - sb[1]
        gap = 8 * SS
        top_y = cy - (hh + gap + sh) // 2
        d.text((tx0 + 2 * SS, top_y - hb[1] + 2 * SS), headline, font=f_head, fill=(6, 4, 2, 225))
        d.text((tx0, top_y - hb[1]), headline, font=f_head, fill=CREAM_GOLD)
        d.text((tx0, top_y + hh + gap - sb[1]), sub_text, font=f_sub, fill=CREAM_SOFT)
    else:
        combined = f"{headline}   —   {sub_text}" if sub_text else headline
        f_line = _fit_single_line_font(d, fonts, "bold", combined, max_tw, 17, min_size_1x=12)
        lb = d.textbbox((0, 0), combined, font=f_line)
        lh = lb[3] - lb[1]
        ty = cy - lh // 2 - lb[1] - SS
        d.text((tx0 + 2 * SS, ty + 2 * SS), combined, font=f_line, fill=(6, 4, 2, 225))
        d.text((tx0, ty), combined, font=f_line, fill=CREAM_GOLD)

    x, y, w, h = _crop_and_save_layer(c2, tex_name)
    return BeatSpec(slot_id, tex_name, x, y, w, h, start_sec, anim_dur, anim_style)


def _render_arrow_beat(
    slot_id: str,
    x_1x: int,
    y_1x: int,
    start_sec: float,
    w_1x: int = 108,
    h_1x: int = 54,
    anim_dur: float = 0.36,
) -> BeatSpec:
    # Arrow sprite is shared across slides so only one T_FF_Slide_GildedArrow.uasset is needed
    return BeatSpec(
        slot_id=slot_id,
        tex_name="T_FF_Slide_GildedArrow",
        x=x_1x,
        y=y_1x,
        w=w_1x,
        h=h_1x,
        start_sec=start_sec,
        anim_dur_sec=anim_dur,
        anim_style="WipeRight",
    )


def _build_all_slides(fonts: FontKit, shared: dict[str, str]) -> list[SlideSpec]:
    vo_timings = _load_vo_phase_timings()

    def slide_window(msg_asset: str, start_sub: int, next_start_sub: int | None) -> tuple[float, float]:
        total_dur, offs = vo_timings[msg_asset]
        s0 = offs[start_sub]
        s1 = offs[next_start_sub] if next_start_sub is not None else total_dur
        return (s0, s1 - s0)

    slides: list[SlideSpec] = []
    sid = 0

    def add_splash(
        phase: int,
        msg_asset: str,
        next_start_sub: int | None,
        top_banner: str,
        bot_banner: str,
        phase_pill: str,
        top_start: float = 0.00,
        bot_start: float = 0.45,
        pill_start: float = 0.85,
        extra_stamp: tuple[str, float] | None = None,
        extra_ribbon: tuple[str, float] | None = None,
    ) -> None:
        nonlocal sid
        p_tag = f"P{phase}_S0"
        s_start, s_dur = slide_window(msg_asset, 0, next_start_sub)
        backdrop_tex = _prepare_mode_a_backdrop(phase, 0)
        is_mode_a = backdrop_tex is not None

        if is_mode_a:
            # Keep y=128..592 illuminated painting completely clear:
            # Top safe band y=0..124, Bottom safe band y=594..716 (with seal clearing x >= 164)
            top_cy = 40
            pill_cy = 98 if extra_ribbon is None else 612
            bot_cy = 656 if extra_ribbon is None else 665
            pill_cx = 640 if extra_ribbon is None else 703
            bot_cx = 703
            bot_max_w = 940
            astrolabe_alpha = 0.13
            hero_tex = backdrop_tex
            hx, hy, hw, hh = 0, 0, VIRTUAL_W, VIRTUAL_H
        else:
            top_cy = 54
            pill_cy = 574
            bot_cy = 634
            pill_cx = 640
            bot_cx = 640
            bot_max_w = 920
            astrolabe_alpha = 0.68
            hero_tex = shared["guild_crest"]
            hx, hy, hw, hh = 375, 98, 530, 530

        beats: list[BeatSpec] = [
            _render_plaque_beat(
                fonts,
                "top_banner",
                f"T_FF_Slide_{p_tag}_TopBanner",
                top_banner,
                top_cy,
                top_start,
                "SlideDown",
                font_size_1x=25 if len(top_banner) > 26 else 30,
                min_w_1x=600,
                max_w_1x=900,
                height_1x=54 if is_mode_a else 62,
            ),
            _render_plaque_beat(
                fonts,
                "bottom_banner",
                f"T_FF_Slide_{p_tag}_BotBanner",
                bot_banner,
                bot_cy,
                bot_start,
                "SlideUp",
                font_size_1x=22 if len(bot_banner) > 40 else 24,
                min_w_1x=660,
                max_w_1x=bot_max_w,
                height_1x=56 if is_mode_a else 60,
                center_x_1x=bot_cx,
            ),
            _render_ribbon_beat(
                fonts,
                "phase_pill",
                f"T_FF_Slide_{p_tag}_PhasePill",
                phase_pill,
                pill_cx,
                pill_cy,
                pill_start,
                "FadeIn",
                font_size_1x=17 if is_mode_a else 18,
                height_1x=34 if is_mode_a else 38,
            ),
        ]
        if extra_stamp:
            beats.append(
                _render_wax_stamp_beat(
                    fonts,
                    "jest_stamp",
                    f"T_FF_Slide_{p_tag}_Stamp",
                    extra_stamp[0],
                    1032 if is_mode_a else 890,
                    540 if is_mode_a else 485,
                    -5.0,
                    extra_stamp[1],
                    font_size_1x=19,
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
                    98 if is_mode_a else 118,
                    extra_ribbon[1],
                    "ScalePop",
                    font_size_1x=17,
                    height_1x=34,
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
                slide_start_sec=s_start,
                display_duration_sec=s_dur,
                hero_tex=hero_tex,
                hero_x=hx,
                hero_y=hy,
                hero_w=hw,
                hero_h=hh,
                astrolabe_cx=640,
                astrolabe_cy=360,
                astrolabe_alpha=astrolabe_alpha,
                show_guild_seal=True,
                beats=beats,
            )
        )
        sid += 1

    def make_mode_a_slide(
        class_name: str,
        phase: int,
        slide_idx: int,
        msg_asset: str,
        start_sub: int,
        next_start_sub: int | None,
        beats: list[BeatSpec],
    ) -> None:
        nonlocal sid
        backdrop = _prepare_mode_a_backdrop(phase, slide_idx)
        if backdrop is None:
            raise FileNotFoundError(f"Missing Mode A plate for Phase {phase} Slide {slide_idx}")
        s_start, s_dur = slide_window(msg_asset, start_sub, next_start_sub)
        slides.append(
            SlideSpec(
                slide_id=sid,
                class_name=class_name,
                phase=phase,
                slide_idx=slide_idx,
                message_asset=msg_asset,
                start_sub_idx=start_sub,
                slide_start_sec=s_start,
                display_duration_sec=s_dur,
                hero_tex=backdrop,
                hero_x=0,
                hero_y=0,
                hero_w=VIRTUAL_W,
                hero_h=VIRTUAL_H,
                astrolabe_cx=640,
                astrolabe_cy=360,
                astrolabe_alpha=0.11,
                show_guild_seal=True,
                beats=beats,
            )
        )
        sid += 1

    # ==================== PHASE 1 ====================
    add_splash(
        phase=1,
        msg_asset="MSG_PA_Phase1_Loading",
        next_start_sub=1,
        top_banner="THE ARCANE GUILD",
        bot_banner="FIRST TRIBUTE CRADLE — ASCENDING",
        phase_pill="PHASE I  •  THE LOWER GALLERY",
        top_start=0.00,
        bot_start=0.45,
        pill_start=0.85,
    )

    make_mode_a_slide(
        "UFFSlide_Phase1_1_ShipmentReady",
        1,
        1,
        "MSG_PA_Phase1_Loading",
        1,
        3,
        [
            _render_header_beat(fonts, "T_FF_Slide_P1_S1_Header", "THE LOWER GALLERY ASCENDS", "GREASED WITH BOG MUD INSTEAD OF TALLOW?"),
            _render_mode_a_card_beat(
                fonts,
                "tribute_0",
                "T_FF_Slide_P1_S1_Item0",
                166,
                598,
                404,
                100,
                "assets/exports/tier02/icons/T_Icon_ClockworkFraming_512.png",
                "Groaning Hoist Gears",
                "Tallow, Apprentice — never bog mud!",
                0.35,
                "ScalePop",
            ),
            _render_arrow_beat("arrow", 582, 612, 6.21, w_1x=144, h_1x=72),
            _render_mode_a_strip_beat(
                fonts,
                "blueprint",
                "T_FF_Slide_P1_S1_Blueprint",
                738,
                598,
                502,
                100,
                "assets/exports/tier00/icons/T_Icon_SpireOfAscension_Phase1_512.png",
                "THREE RIVAL SCRYERS STARTLED",
                "Gawking across the ridge at my silhouette",
                6.56,
                "SlideLeft",
            ),
        ],
    )

    make_mode_a_slide(
        "UFFSlide_Phase1_2_Upcoming",
        1,
        2,
        "MSG_PA_Phase1_Loading",
        3,
        5,
        [
            _render_header_beat(fonts, "T_FF_Slide_P1_S2_Header", "HIGH SANCTUM ENVY", "CLOCKWORK FRAMING & WROUGHT IRON PLATE", compact_for_ribbon=True),
            _render_ribbon_beat(fonts, "ribbon", "T_FF_Slide_P1_S2_Ribbon", "LADY MORWENNA SQUINTING THROUGH HER OPERA GLASS", 640, 96, 0.55, "FadeIn"),
            _render_mode_a_card_beat(fonts, "card_0", "T_FF_Slide_P1_S2_Card0", 166, 598, 258, 100, "assets/exports/mam/icons/T_Icon_ClockworkExplorer_512.png", "Lady Morwenna", "Jeweled opera glass", 2.20, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_1", "T_FF_Slide_P1_S2_Card1", 438, 598, 258, 100, "assets/exports/tier02/icons/T_Icon_ClockworkFraming_512.png", "Clockwork Framing", "To real refinement", 7.70, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_2", "T_FF_Slide_P1_S2_Card2", 710, 598, 258, 100, "assets/exports/tier00/icons/T_Icon_WroughtIronPlate_512.png", "Wrought Iron Plate", "Forged Guild craft", 8.90, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_3", "T_FF_Slide_P1_S2_Card3", 982, 598, 258, 100, None, "Spire Upper Ward", "True refinement", 10.10, "ScalePop", custom_medallion="guild_seal"),
        ],
    )

    make_mode_a_slide(
        "UFFSlide_Phase1_3_NextObjective",
        1,
        3,
        "MSG_PA_Phase1_Loading",
        5,
        None,
        [
            _render_header_beat(fonts, "T_FF_Slide_P1_S3_Header", "HIGH SANCTUM SANCTUARY", "MIND MY PORTRAIT EASEL & POLISHED STONEWORK!"),
            _render_mode_a_card_beat(fonts, "req_0", "T_FF_Slide_P1_S3_Req0", 166, 532, 348, 56, "assets/exports/tier00/icons/T_Icon_HearthBurner_512.png", "Hearth Soot Alert", "Smudge on my easel!", 0.45, "SlideRight"),
            _render_mode_a_card_beat(fonts, "req_1", "T_FF_Slide_P1_S3_Req1", 529, 532, 348, 56, "assets/exports/tier03/icons/T_Icon_SpireFramingTruss_512.png", "Upper Ward Bound", "Uncontained genius", 8.67, "SlideRight"),
            _render_mode_a_card_beat(fonts, "req_2", "T_FF_Slide_P1_S3_Req2", 892, 532, 348, 56, "assets/exports/tier02/icons/T_Icon_DressedStoneWall_512.png", "Polished Stonework", "Keep your grime away!", 16.13, "SlideRight"),
            _render_arrow_beat("arrow", 172, 594, 8.32, w_1x=104, h_1x=52),
            _render_mode_a_strip_beat(
                fonts,
                "spire_dest",
                "T_FF_Slide_P1_S3_Spire",
                288,
                594,
                952,
                52,
                "assets/exports/tier02/icons/T_Icon_SpireOfAscension_Phase2_512.png",
                "UPPER WARD",
                "STAND CLEAR & LOOK SUITABLY IMPRESSED",
                8.77,
                "ScalePop",
            ),
            _render_plaque_beat(fonts, "vow_plaque", "T_FF_Slide_P1_S3_Plaque", "KEEP YOUR GRIME OFF MY POLISHED STONEWORK", 679, 16.73, "SlideUp", center_x_1x=703, height_1x=50),
        ],
    )

    # ==================== PHASE 2 ====================
    add_splash(
        phase=2,
        msg_asset="MSG_PA_Phase2_Loading",
        next_start_sub=1,
        top_banner="THE ARCANE GUILD",
        bot_banner="SECOND SHIPMENT — IMMACULATE ARCHITECTURAL VISION",
        phase_pill="PHASE II  •  SANCTUM SCAFFOLDING",
        top_start=0.00,
        bot_start=0.40,
        pill_start=0.75,
    )

    make_mode_a_slide(
        "UFFSlide_Phase2_1_ShipmentReady",
        2,
        1,
        "MSG_PA_Phase2_Loading",
        1,
        3,
        [
            _render_header_beat(fonts, "T_FF_Slide_P2_S1_Header", "SANCTUM SCAFFOLDING", "ALMOST AS IF THE SPIRE APPRECIATES REAL NOBILITY"),
            _render_mode_a_card_beat(fonts, "req_0", "T_FF_Slide_P2_S1_Item0", 166, 590, 348, 56, "assets/exports/tier03/icons/T_Icon_SpireFramingTruss_512.png", "Spire Framing Trusses", "Accepted gracefully", 0.35, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_1", "T_FF_Slide_P2_S1_Item1", 529, 590, 348, 56, "assets/exports/tier02/icons/T_Icon_ClockworkFraming_512.png", "Clockwork Framing", "Ascending smoothly", 0.90, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_2", "T_FF_Slide_P2_S1_Item2", 892, 590, 348, 56, "assets/exports/tier00/icons/T_Icon_HearthBurner_512.png", "Marble Hearth Lounge", "Exhausting ordeal!", 8.73, "ScalePop"),
            _render_arrow_beat("arrow", 172, 652, 8.43, w_1x=108, h_1x=54),
            _render_mode_a_strip_beat(
                fonts,
                "blueprint",
                "T_FF_Slide_P2_S1_Blueprint",
                292,
                652,
                948,
                54,
                "assets/exports/tier02/icons/T_Icon_SpireOfAscension_Phase2_512.png",
                "RECLINING BESIDE MY MARBLE HEARTH",
                "Recovering from the ordeal of watching you hammer",
                8.88,
                "SlideLeft",
            ),
        ],
    )

    make_mode_a_slide(
        "UFFSlide_Phase2_2_Upcoming",
        2,
        2,
        "MSG_PA_Phase2_Loading",
        3,
        6,
        [
            _render_header_beat(fonts, "T_FF_Slide_P2_S2_Header", "CAPITAL PARCHMENT PANIC", "MORWENNA WEEPING INTO HER SLEEVES", compact_for_ribbon=True),
            _render_ribbon_beat(fonts, "ribbon", "T_FF_Slide_P2_S2_Ribbon", "WARDING PARCHMENT PRICES TRIPLED IN THE CAPITAL", 640, 96, 0.65, "FadeIn"),
            _render_mode_a_card_beat(fonts, "card_0", "T_FF_Slide_P2_S2_Card0", 166, 598, 258, 100, "assets/exports/tier02/icons/T_Icon_GuildWrit_512.png", "Panicked Circles", "Drawing protection nonstop", 2.50, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_1", "T_FF_Slide_P2_S2_Card1", 438, 598, 258, 100, "assets/exports/tier04/icons/T_Icon_DraftingPavilion_512.png", "Vulgarly Colossal", "She is entirely correct", 7.43, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_2", "T_FF_Slide_P2_S2_Card2", 710, 598, 258, 100, "assets/exports/tier03/icons/T_Icon_BrassFoundry_512.png", "Grand Brass Collar", "Locks above cloudline", 15.04, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_3", "T_FF_Slide_P2_S2_Card3", 982, 598, 258, 100, None, "Lady Morwenna", "Weeping into sleeves", 16.89, "ScalePop", custom_medallion="guild_seal"),
        ],
    )

    make_mode_a_slide(
        "UFFSlide_Phase2_3_NextObjective",
        2,
        3,
        "MSG_PA_Phase2_Loading",
        6,
        None,
        [
            _render_header_beat(fonts, "T_FF_Slide_P2_S3_Header", "STILL CLIMBING SKYWARD", "FEED THOSE STONE BLOOMERIES & MEND THAT PIPE!"),
            _render_mode_a_card_beat(fonts, "req_0", "T_FF_Slide_P2_S3_Req0", 166, 532, 348, 56, "assets/exports/tier00/icons/T_Icon_StoneBloomery_512.png", "Stone Bloomeries", "Keep hearth coals burning", 0.35, "SlideRight"),
            _render_mode_a_card_beat(fonts, "req_1", "T_FF_Slide_P2_S3_Req1", 529, 532, 348, 56, "assets/exports/tier00/icons/T_Icon_HearthBurner_512.png", "Idle Smoke Check", "Pathetic from up here", 1.35, "SlideRight"),
            _render_mode_a_card_beat(fonts, "req_2", "T_FF_Slide_P2_S3_Req2", 892, 532, 348, 56, "assets/exports/tier03/icons/T_Icon_CopperPipe_Mk1_512.png", "Rattling Copper Pipe", "Mend before I notice!", 6.33, "SlideRight"),
            _render_arrow_beat("arrow", 172, 594, 5.98, w_1x=104, h_1x=52),
            _render_mode_a_strip_beat(
                fonts,
                "spire_dest",
                "T_FF_Slide_P2_S3_Spire",
                288,
                594,
                952,
                52,
                "assets/exports/tier04/icons/T_Icon_SpireOfAscension_Phase3_512.png",
                "TAKE A TINY BOW",
                "Then go mend that rattling pipe cleanly",
                6.43,
                "ScalePop",
            ),
            _render_plaque_beat(fonts, "vow_plaque", "T_FF_Slide_P2_S3_Plaque", "KEEP BLOOMERIES FED — MEND THAT RATTLING PIPE", 679, 7.78, "SlideUp", center_x_1x=703, height_1x=50),
        ],
    )

    # ==================== PHASE 3 ====================
    add_splash(
        phase=3,
        msg_asset="MSG_PA_Phase3_Loading",
        next_start_sub=1,
        top_banner="THE ARCANE GUILD",
        bot_banner="THIRD GRAND OFFERING — GLOWING WITH SPITE",
        phase_pill="PHASE III  •  THE CITADEL CORE",
        top_start=0.00,
        bot_start=0.45,
        pill_start=0.85,
    )

    make_mode_a_slide(
        "UFFSlide_Phase3_1_ShipmentReady",
        3,
        1,
        "MSG_PA_Phase3_Loading",
        1,
        3,
        [
            _render_header_beat(fonts, "T_FF_Slide_P3_S1_Header", "UNRIVALED ARCANE MASTERY", "WET MOSS & PEAT INDEED — MOCK ARCHMAGE VAELEN!"),
            _render_mode_a_card_beat(fonts, "req_0", "T_FF_Slide_P3_S1_Item0", 166, 590, 348, 56, "assets/exports/tier06/icons/T_Icon_ClockworkDriveEngine_512.png", "Clanking Pistons", "Hymn to my brilliance", 0.35, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_1", "T_FF_Slide_P3_S1_Item1", 529, 590, 348, 56, "assets/exports/tier06/icons/T_Icon_CelestialGyroscope_512.png", "Humming Brass Coils", "Pure arcane mastery", 1.15, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_2", "T_FF_Slide_P3_S1_Item2", 892, 590, 348, 56, "assets/exports/tier02/icons/T_Icon_MulchedBiomass_512.png", "Vaelen's Claim", "'Only wet moss & peat!'", 7.34, "ScalePop"),
            _render_arrow_beat("arrow", 172, 652, 6.99, w_1x=108, h_1x=54),
            _render_mode_a_strip_beat(
                fonts,
                "blueprint",
                "T_FF_Slide_P3_S1_Blueprint",
                292,
                652,
                948,
                54,
                "assets/exports/tier04/icons/T_Icon_SpireOfAscension_Phase3_512.png",
                "THE CITADEL CORE RISES",
                "Archmage Vaelen glumly inspecting soggy moss & peat",
                7.44,
                "SlideLeft",
            ),
        ],
    )

    make_mode_a_slide(
        "UFFSlide_Phase3_2_Upcoming",
        3,
        2,
        "MSG_PA_Phase3_Loading",
        3,
        6,
        [
            _render_header_beat(fonts, "T_FF_Slide_P3_S2_Header", "TRIBUTE TO AN EMPEROR", "MIND MY CANDIED FIGS & BROCADE DOUBLET!"),
            _render_mode_a_card_beat(fonts, "card_0", "T_FF_Slide_P3_S2_Card0", 166, 564, 258, 68, "assets/exports/tier06/icons/T_Icon_ClockworkDriveEngine_512.png", "Drive Engines", "Pouring skyward", 0.50, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_1", "T_FF_Slide_P3_S2_Card1", 438, 564, 258, 68, "assets/exports/tier06/icons/T_Icon_CelestialGyroscope_512.png", "Celestial Gyros", "Imperial tribute", 1.80, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_2", "T_FF_Slide_P3_S2_Card2", 710, 564, 258, 68, "assets/exports/mam/icons/T_Icon_Paleberry_512.png", "Candied Figs", "Spilled laughing", 7.12, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_3", "T_FF_Slide_P3_S2_Card3", 982, 564, 258, 68, None, "Brocade Doublet", "Scrub till autumn!", 12.09, "SlideUp", custom_medallion="guild_seal"),
            _render_wax_stamp_beat(fonts, "doublet_stamp", "T_FF_Slide_P3_S2_Stamp", "NO STAINS ON MY BROCADE DOUBLET!", 704, 668, -2.5, 13.54, font_size_1x=19),
        ],
    )

    make_mode_a_slide(
        "UFFSlide_Phase3_3_NextObjective",
        3,
        3,
        "MSG_PA_Phase3_Loading",
        6,
        8,
        [
            _render_header_beat(fonts, "T_FF_Slide_P3_S3_Header", "PIERCING THE ALPINE MIST", "EMBARRASSING THE VERY MOUNTAIN PEAKS"),
            _render_mode_a_card_beat(fonts, "req_0", "T_FF_Slide_P3_S3_Req0", 166, 532, 258, 56, "assets/exports/tier08/icons/T_Icon_SpireOfAscension_Phase4_512.png", "Spire Silhouette", "Piercing silver clouds", 0.30, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_1", "T_FF_Slide_P3_S3_Req1", 438, 532, 258, 56, "assets/exports/mam/icons/T_Icon_AstralOre_512.png", "Mountain Peaks", "Properly embarrassed", 1.10, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_2", "T_FF_Slide_P3_S3_Req2", 710, 532, 258, 56, "assets/exports/tier00/icons/T_Icon_WoodcuttersAxe_512.png", "Woodcutter's Axe", "Clumsy early swings", 6.78, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_3", "T_FF_Slide_P3_S3_Req3", 982, 532, 258, 56, "assets/exports/tier00/icons/T_Icon_ArchitectsStaff_512.png", "Spared Kneecap", "Narrowly avoided!", 7.68, "ScalePop"),
            _render_arrow_beat("arrow", 172, 594, 6.53, w_1x=104, h_1x=52),
            _render_mode_a_strip_beat(
                fonts,
                "spire_dest",
                "T_FF_Slide_P3_S3_Spire",
                288,
                594,
                952,
                52,
                "assets/exports/tier08/icons/T_Icon_SpireOfAscension_Phase4_512.png",
                "SPIRE VS. MOUNTAINS",
                "Dwarfed summits vs. your clumsy Woodcutter's Axe past",
                2.20,
                "ScalePop",
            ),
            _render_plaque_beat(fonts, "vow_plaque", "T_FF_Slide_P3_S3_Plaque", "FROM WOODCUTTER'S AXE TO HIGH CONCLAVE ENVY", 679, 8.53, "SlideUp", center_x_1x=703, height_1x=50),
        ],
    )

    make_mode_a_slide(
        "UFFSlide_Phase3_4_Chronicles",
        3,
        4,
        "MSG_PA_Phase3_Loading",
        8,
        None,
        [
            _render_header_beat(fonts, "T_FF_Slide_P3_S4_Header", "MASTER'S SEVERE ASSESSMENT", "THE HIGH CONCLAVE IS WATCHING"),
            _render_mode_a_card_beat(fonts, "assess_0", "T_FF_Slide_P3_S4_Card0", 166, 590, 348, 58, "assets/exports/tier00/icons/T_Icon_ArchitectsStaff_512.png", "Almost Tolerable", "Passable Architect's Staff", 0.35, "SlideUp"),
            _render_mode_a_card_beat(fonts, "assess_1", "T_FF_Slide_P3_S4_Card1", 529, 590, 348, 58, "assets/exports/tier03/icons/T_Icon_BrassValve_512.png", "Crooked Eastern Seam", "Before my eye twitches!", 6.89, "SlideUp"),
            _render_mode_a_card_beat(fonts, "assess_2", "T_FF_Slide_P3_S4_Card2", 892, 590, 348, 58, "assets/exports/tier03/icons/T_Icon_SteamTurbine_512.png", "Brass Steam Turbines", "Roaring through storm wards", 12.68, "SlideUp"),
            _render_plaque_beat(fonts, "closing_plaque", "T_FF_Slide_P3_S4_Plaque", "SOON THE HIGH CONCLAVE ADMITS WHO RULES THE CRAFT", 679, 19.26, "FadeIn", center_x_1x=703, height_1x=50),
        ],
    )

    # ==================== PHASE 4 ====================
    add_splash(
        phase=4,
        msg_asset="MSG_PA_Phase4_Loading",
        next_start_sub=1,
        top_banner="THE ARCANE GUILD — FOURTH ASCENSION",
        bot_banner="ASTRAL CHRONOMETERS & STARFIRE ENGINES SOARING",
        phase_pill="PHASE IV  •  THE CELESTIAL CROWN",
        top_start=0.00,
        bot_start=0.50,
        pill_start=0.90,
        extra_stamp=("BLINKING THROUGH COAL DUST!", 5.20),
    )

    make_mode_a_slide(
        "UFFSlide_Phase4_1_ShipmentReady",
        4,
        1,
        "MSG_PA_Phase4_Loading",
        1,
        3,
        [
            _render_header_beat(fonts, "T_FF_Slide_P4_S1_Header", "FIVE CENTURIES CRACKING", "ARCHMAGE VAELEN PROVED SPECTACULARLY WRONG"),
            _render_mode_a_card_beat(fonts, "req_0", "T_FF_Slide_P4_S1_Item0", 166, 590, 258, 56, "assets/exports/tier01/icons/T_Icon_RunicCipherSlate_512.png", "Conclave Tradition", "Cracking down middle", 0.35, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_1", "T_FF_Slide_P4_S1_Item1", 438, 590, 258, 56, "assets/exports/tier08/icons/T_Icon_AetherFluxCore_512.png", "Tremor Underfoot", "Historic seismic shift", 1.35, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_2", "T_FF_Slide_P4_S1_Item2", 710, 590, 258, 56, "assets/exports/tier08/icons/T_Icon_VoidShardOre_512.png", "Void-Shard Ore", "Bound unexploded!", 8.04, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_3", "T_FF_Slide_P4_S1_Item3", 982, 590, 258, 56, "assets/exports/tier07/icons/T_Icon_SkySilverIngot_512.png", "Sky-Silver Ingots", "Automated continuous", 9.14, "ScalePop"),
            _render_arrow_beat("arrow", 172, 652, 7.69, w_1x=108, h_1x=54),
            _render_mode_a_strip_beat(
                fonts,
                "blueprint",
                "T_FF_Slide_P4_S1_Blueprint",
                292,
                652,
                948,
                54,
                "assets/exports/tier08/icons/T_Icon_SpireOfAscension_Phase4_512.png",
                "VAELEN'S BLAST SHIELD UNNEEDED",
                "Half a province completely unexploded",
                9.89,
                "SlideLeft",
            ),
        ],
    )

    make_mode_a_slide(
        "UFFSlide_Phase4_2_Upcoming",
        4,
        2,
        "MSG_PA_Phase4_Loading",
        3,
        5,
        [
            _render_header_beat(fonts, "T_FF_Slide_P4_S2_Header", "A PLEASANT SURPRISE", "TWO HILLS STILL INTACT BY MIDWEEK", compact_for_ribbon=True),
            _render_ribbon_beat(fonts, "ribbon", "T_FF_Slide_P4_S2_Ribbon", "EXPECTED TWO EXPLODED HILLS BY MIDWEEK — WELL DONE!", 640, 96, 0.50, "FadeIn"),
            _render_mode_a_card_beat(fonts, "card_0", "T_FF_Slide_P4_S2_Card0", 166, 598, 258, 100, "assets/exports/mam/icons/T_Icon_AlchemicalDetonator_512.png", "Elderglen Hill I", "Still standing intact", 1.25, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_1", "T_FF_Slide_P4_S2_Card1", 438, 598, 258, 100, "assets/exports/tier04/icons/T_Icon_BlastingPowder_512.png", "Elderglen Hill II", "Zero craters today!", 2.35, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_2", "T_FF_Slide_P4_S2_Card2", 710, 598, 258, 100, "assets/exports/mam/icons/T_Icon_AstralScryingSpire_512.png", "My Watchful Eye", "Heavy glare burden", 6.64, "SlideUp"),
            _render_mode_a_card_beat(fonts, "card_3", "T_FF_Slide_P4_S2_Card3", 982, 598, 258, 100, None, "Stern Disapproval", "Fixing your mistakes", 8.14, "SlideUp", custom_medallion="guild_seal"),
        ],
    )

    make_mode_a_slide(
        "UFFSlide_Phase4_3_NextObjective",
        4,
        3,
        "MSG_PA_Phase4_Loading",
        5,
        7,
        [
            _render_header_beat(fonts, "T_FF_Slide_P4_S3_Header", "ABOVE THE THUNDERHEADS", "A GLEAMING BLADE AIMED AT THE COUNCIL'S PRIDE"),
            _render_mode_a_card_beat(fonts, "req_0", "T_FF_Slide_P4_S3_Req0", 166, 532, 258, 56, "assets/exports/mam/icons/T_Icon_AstralScryingSpire_512.png", "Piercing Gaze", "From High Sanctum", 0.35, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_1", "T_FF_Slide_P4_S3_Req1", 438, 532, 258, 56, "assets/exports/tier00/icons/T_Icon_ConduitBraid_512.png", "Unknotted Conduits", "Razor-straight lines", 1.65, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_2", "T_FF_Slide_P4_S3_Req2", 710, 532, 258, 56, "assets/exports/tier08/icons/T_Icon_StarfirePropulsionEngine_512.png", "Past Thunderheads", "Storms defeated", 8.50, "ScalePop"),
            _render_mode_a_card_beat(fonts, "req_3", "T_FF_Slide_P4_S3_Req3", 982, 532, 258, 56, "assets/exports/tier08/icons/T_Icon_CondensedStarCore_512.png", "Gleaming Blade", "Aimed at Council", 9.60, "ScalePop"),
            _render_arrow_beat("arrow", 172, 594, 8.25, w_1x=104, h_1x=52),
            _render_mode_a_strip_beat(
                fonts,
                "blueprint",
                "T_FF_Slide_P4_S3_Blueprint",
                288,
                594,
                952,
                52,
                "assets/exports/tier09/icons/T_Icon_SpireOfAscension_Phase5_512.png",
                "SPIRE-BLADE RISING",
                "Past thunderheads with razor-straight braided Conduits",
                8.70,
                "ScalePop",
            ),
            _render_plaque_beat(fonts, "duty_plaque", "T_FF_Slide_P4_S3_Plaque", "A GLEAMING BLADE AIMED AT THE COUNCIL'S PRIDE", 679, 10.75, "SlideUp", center_x_1x=703, height_1x=50),
        ],
    )

    make_mode_a_slide(
        "UFFSlide_Phase4_4_Counsel",
        4,
        4,
        "MSG_PA_Phase4_Loading",
        7,
        None,
        [
            _render_header_beat(fonts, "T_FF_Slide_P4_S4_Header", "ONE PHASE FROM LEGEND", "FURNACES HOTTER — COMMEMORATIVE MONUMENT AHEAD"),
            _render_mode_a_card_beat(fonts, "counsel_0", "T_FF_Slide_P4_S4_Card0", 166, 598, 348, 100, "assets/exports/tier00/icons/T_Icon_HearthBurner_512.png", "FURNACES HOTTER!", "Keep heads low through Phase IV", 0.35, "SlideUp"),
            _render_mode_a_card_beat(fonts, "counsel_1", "T_FF_Slide_P4_S4_Card1", 529, 598, 348, 100, "assets/exports/tier09/icons/T_Icon_SpireOfAscension_Phase5_512.png", "ONE SUPREME PHASE", "Separates Aldric from legend", 2.25, "SlideUp"),
            _render_mode_a_card_beat(fonts, "counsel_2", "T_FF_Slide_P4_S4_Card2", 892, 598, 348, 100, "assets/exports/tier07/icons/T_Icon_ArchmageGrimoire_512.png", "MARBLE STATUE DECREE", "Heroic monument of Myself!", 7.59, "SlideUp"),
        ],
    )

    # ==================== PHASE 5 ====================
    add_splash(
        phase=5,
        msg_asset="MSG_PA_Phase5_Loading",
        next_start_sub=1,
        top_banner="THE ARCANE GUILD — FIFTH & FINAL TRIBUTE",
        bot_banner="ASTRAL SIGIL LATTICES & GRAND GRIMOIRE NEXUSES",
        phase_pill="PHASE V  •  FINAL ASCENSION",
        top_start=0.00,
        bot_start=0.45,
        pill_start=0.85,
        extra_ribbon=("CLIMBING TOWARD THE WAITING HEAVENS", 3.20),
    )

    make_mode_a_slide(
        "UFFSlide_Phase5_1_Marvel",
        5,
        1,
        "MSG_PA_Phase5_Loading",
        1,
        3,
        [
            _render_header_beat(fonts, "T_FF_Slide_P5_S1_Header", "FORTY WINTERS IN THE MAKING", "SELF-STIRRING CAULDRONS TO GLORIOUS VENGEANCE"),
            _render_mode_a_card_beat(
                fonts,
                "marvel_0",
                "T_FF_Slide_P5_S1_Card0",
                166,
                564,
                528,
                68,
                "assets/exports/tier07/icons/T_Icon_ArchmageGrimoire_512.png",
                "CAULDRON DISSERTATION",
                "Forty winters since Vaelen mocked my ladles",
                0.35,
                "SlideUp",
            ),
            _render_mode_a_card_beat(
                fonts,
                "marvel_1",
                "T_FF_Slide_P5_S1_Card1",
                712,
                564,
                528,
                68,
                "assets/exports/tier06/icons/T_Icon_MithrilSteamTurbine_512.png",
                "EVERY FURNACE & CONDUIT",
                "Forged across Elderglen for sweet payback",
                6.72,
                "SlideUp",
            ),
            _render_wax_stamp_beat(fonts, "vengeance_stamp", "T_FF_Slide_P5_S1_Stamp", "AT LAST: SWEETEST VENGEANCE!", 704, 668, -2.5, 9.57, font_size_1x=19),
        ],
    )

    # Note: keep x >= 1000 in bottom band free on p5_s2 to preserve the wheelbarrow apprentice vignette!
    make_mode_a_slide(
        "UFFSlide_Phase5_2_Finale",
        5,
        2,
        "MSG_PA_Phase5_Loading",
        3,
        None,
        [
            _render_header_beat(fonts, "T_FF_Slide_P5_S2_Header", "VICTORY PREPARATIONS", "SPELLING GREATNESS WITH AN 'A'"),
            _render_mode_a_card_beat(
                fonts,
                "finale_0",
                "T_FF_Slide_P5_S2_Card0",
                166,
                590,
                404,
                58,
                "assets/exports/tier00/icons/T_Icon_ScholarsStudy_512.png",
                "SIXTEEN-PAGE SPEECH",
                "Robes pressed & crystal flute filled",
                0.35,
                "SlideUp",
            ),
            _render_mode_a_card_beat(
                fonts,
                "finale_1",
                "T_FF_Slide_P5_S2_Card1",
                584,
                590,
                404,
                58,
                "assets/exports/tier00/icons/T_Icon_WoodcuttersAxe_512.png",
                "APPENDIX F: FOOTNOTE",
                "Your brisk dirt-hauling credit",
                8.18,
                "SlideUp",
            ),
            _render_plaque_beat(
                fonts,
                "final_plaque",
                "T_FF_Slide_P5_S2_Plaque",
                "HISTORY BEGINS SPELLING GREATNESS WITH AN 'A'!",
                679,
                13.65,
                "FadeIn",
                font_size_1x=20,
                min_w_1x=580,
                max_w_1x=822,
                height_1x=50,
                center_x_1x=577,
            ),
        ],
    )

    assert len(slides) == 21, f"Expected 21 slides, got {len(slides)}"
    total_beats = sum(len(s.beats) for s in slides)
    assert total_beats == 111, f"Expected 111 beats, got {total_beats}"

    for s in slides:
        for b in s.beats:
            assert 0.0 <= b.start_sec <= max(0.0, s.display_duration_sec - 0.50), (
                f"{s.class_name}/{b.slot_id}: beat start {b.start_sec:.2f}s exceeds window {s.display_duration_sec:.2f}s"
            )

    return slides


def _write_ue_manifest(shared: dict[str, str], slides: list[SlideSpec]) -> None:
    tex_names: set[str] = set()
    for ue_path in shared.values():
        tex_names.add(ue_path.split("/")[-1].split(".")[0])
    for s in slides:
        if s.hero_tex:
            tex_names.add(s.hero_tex.split("/")[-1].split(".")[0])
        for b in s.beats:
            tex_names.add(b.tex_name)

    icons = []
    for name in sorted(tex_names):
        icons.append(
            {
                "name": name,
                "dest_folder": "/FantisFactoryIcons/UI/Slides",
                "kind": "ui_clamp",
                "file": f"assets/video/spire_slides/ue_layers/{name}.png",
            }
        )

    manifest = {
        "icons": icons,
        "save_dirs": ["/FantisFactoryIcons/UI/Slides"],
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
            is_start = sub_idx == active.start_sub_idx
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
    is_full_bleed = bool(slide.hero_tex) and slide.hero_w >= 1200 and slide.hero_h >= 680

    if is_full_bleed:
        hname = slide.hero_tex.split("/")[-1].split(".")[0]
        him = Image.open(UE_LAYERS_DIR / f"{hname}.png").convert("RGBA").resize((slide.hero_w, slide.hero_h), Image.Resampling.LANCZOS)
        bg.alpha_composite(him, (slide.hero_x, slide.hero_y))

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

    if slide.hero_tex and not is_full_bleed:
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
