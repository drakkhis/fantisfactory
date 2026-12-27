#!/usr/bin/env python3
"""Compose FantisFactory's silent 1920x1080@30fps custom cockpit intro video."""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
PLATES_DIR = REPO_ROOT / "assets" / "video" / "intro_plates"
DEFAULT_OUT_WEBM = REPO_ROOT / "FantisFactory" / "Movies" / "Fantis_Intro_NoAudio.webm"
DEFAULT_OUT_FRAMES_DIR = REPO_ROOT / "FantisFactory" / "Movies" / "IntroFrames"
QA_CONTACT_PATH = REPO_ROOT / "assets" / "video" / "QA_Fantis_Intro_Contact.png"
QA_GLITCH_PATH = REPO_ROOT / "assets" / "video" / "QA_Fantis_Intro_Glitch.png"

WIDTH = 1920
HEIGHT = 1080
FPS = 30
TOTAL_FRAMES = 1978  # Exact match to vanilla Satisfactory_Intro_v2_NoAudio_BotLoad.mp4 (65.933333s)
IMG_WIDTH = 960
IMG_HEIGHT = 540
IMG_FPS = 24
IMG_TOTAL_FRAMES = 1582  # 1582 / 24 = 65.9167s at UImgMediaSettings::DefaultFrameRate (24/1)


def find_font(candidates: Iterable[str], size: int) -> ImageFont.FreeTypeFont:
    for path_str in candidates:
        p = Path(path_str)
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    raise RuntimeError(f"None of the required font files exist: {list(candidates)}")


def load_plate(name: str) -> Image.Image:
    p = PLATES_DIR / name
    if not p.exists():
        raise RuntimeError(f"Missing intro plate: {p}")
    img = Image.open(p).convert("RGB")
    if img.size != (WIDTH, HEIGHT):
        img = img.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    return img


def make_parchment_canvas(crest_plate: Image.Image) -> Image.Image:
    """Build a clean evenly-lit warm aged-vellum drafting background from plate_01_crest interior."""
    base_patch = (
        crest_plate.crop((140, 120, 440, 960))
        .resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC)
        .filter(ImageFilter.GaussianBlur(radius=8))
    )
    rng = np.random.default_rng(777)
    grain = rng.normal(0.0, 2.2, (HEIGHT, WIDTH, 1)).astype(np.float32)
    arr = np.clip(np.asarray(base_patch, dtype=np.float32) + grain, 0, 255).astype(np.uint8)
    canvas = Image.fromarray(arr, mode="RGB")

    # Add subtle illuminated drafting grid and warm radial glow
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    grid_color = (145, 114, 72, 34)
    for x in range(80, WIDTH, 80):
        draw.line([(x, 54), (x, HEIGHT - 54)], fill=grid_color, width=1)
    for y in range(60, HEIGHT, 80):
        draw.line([(54, y), (WIDTH - 54, y)], fill=grid_color, width=1)

    # Corner scroll border frame
    gold = (168, 126, 56, 170)
    dark_ink = (78, 56, 34, 150)
    draw.rectangle([38, 34, WIDTH - 38, HEIGHT - 34], outline=gold, width=3)
    draw.rectangle([48, 44, WIDTH - 48, HEIGHT - 44], outline=dark_ink, width=1)
    for cx, cy in ((38, 34), (WIDTH - 38, 34), (38, HEIGHT - 34), (WIDTH - 38, HEIGHT - 34)):
        draw.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(224, 198, 148, 220), outline=gold, width=2)

    out = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
    return out


def make_vignette_mask(strength: float = 0.34) -> np.ndarray:
    """Smooth elliptical edge darkening multiplier in [1-strength .. 1.0]."""
    y = np.linspace(-1.0, 1.0, HEIGHT, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, WIDTH, dtype=np.float32)[None, :]
    r2 = (x * x) * 0.92 + (y * y) * 1.05
    vig = 1.0 - strength * np.clip((r2 - 0.35) / 1.15, 0.0, 1.0) ** 1.35
    return vig[:, :, None]


def ken_burns_crop(img: Image.Image, zoom: float, pan_x: float = 0.0, pan_y: float = 0.0) -> Image.Image:
    """Fast cropped zoom/pan around center (pan_x/pan_y in [-1, 1] fraction of free margin)."""
    if zoom <= 1.0005 and abs(pan_x) < 1e-4 and abs(pan_y) < 1e-4:
        return img
    cw = max(64, int(round(WIDTH / zoom)))
    ch = max(64, int(round(HEIGHT / zoom)))
    max_dx = max(0.0, (WIDTH - cw) * 0.5)
    max_dy = max(0.0, (HEIGHT - ch) * 0.5)
    left = int(round((WIDTH - cw) * 0.5 + pan_x * max_dx))
    top = int(round((HEIGHT - ch) * 0.5 + pan_y * max_dy))
    left = max(0, min(WIDTH - cw, left))
    top = max(0, min(HEIGHT - ch, top))
    cropped = img.crop((left, top, left + cw, top + ch))
    return cropped.resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    shadow: tuple[int, int, int, int] = (12, 8, 4, 210),
    shadow_offset: tuple[int, int] = (2, 3),
    stroke_width: int = 0,
    stroke_fill: tuple[int, int, int, int] | None = None,
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    tw = bbox[2] - bbox[0]
    x = (WIDTH - tw) // 2 - bbox[0]
    if shadow[3] > 0:
        draw.text((x + shadow_offset[0], y + shadow_offset[1]), text, font=font, fill=shadow)
    draw.text(
        (x, y),
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )


def make_ironwood_plaque(
    label: str,
    font: ImageFont.FreeTypeFont,
    width: int = 620,
    height: int = 76,
) -> Image.Image:
    """Render a crisp dark-ironwood & double-gold-bordered plaque RGBA sprite."""
    plaque = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(plaque)

    # Drop shadow
    draw.rounded_rectangle([6, 8, width - 2, height - 1], radius=14, fill=(10, 6, 4, 150))
    # Dark ironwood body
    draw.rounded_rectangle([2, 2, width - 6, height - 6], radius=13, fill=(30, 21, 15, 236))
    # Outer brass/gold trim & fine inner gold fillet
    draw.rounded_rectangle([2, 2, width - 6, height - 6], radius=13, outline=(212, 168, 78, 255), width=3)
    draw.rounded_rectangle([8, 8, width - 12, height - 12], radius=9, outline=(156, 118, 48, 200), width=1)

    # Ornate end diamonds
    cy = (height - 4) // 2
    for dx in (28, width - 32):
        pts = [(dx, cy - 8), (dx + 8, cy), (dx, cy + 8), (dx - 8, cy)]
        draw.polygon(pts, fill=(226, 184, 96, 255), outline=(90, 62, 22, 255))

    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (width - 4 - tw) // 2 - bbox[0]
    ty = (height - 4 - th) // 2 - bbox[1] - 1
    draw.text((tx + 2, ty + 2), label, font=font, fill=(8, 5, 2, 220))
    draw.text((tx, ty), label, font=font, fill=(246, 228, 178, 255))
    return plaque


def make_guild_seal(size: int = 164) -> Image.Image:
    """Create the animated bottom-left gilded Arcane Guild wax-seal emblem RGBA sprite."""
    seal = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(seal)
    cx = size // 2
    cy = size // 2

    # Soft dark halo behind seal
    draw.ellipse([6, 8, size - 6, size - 4], fill=(12, 8, 5, 130))
    # Burnished brass bezel + deep ruby wax center
    r_outer = size // 2 - 10
    draw.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], fill=(104, 24, 22, 248), outline=(222, 178, 84, 255), width=4)
    r_mid = r_outer - 10
    draw.ellipse([cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid], outline=(240, 206, 124, 220), width=2)

    # 8 compass rays & arcane Spire silhouette inside seal
    for i in range(8):
        ang = math.radians(i * 45.0)
        r1 = r_mid - 2
        r2 = r_mid - (14 if i % 2 == 0 else 8)
        draw.line(
            [(cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)), (cx + r2 * math.cos(ang), cy + r2 * math.sin(ang))],
            fill=(236, 198, 108, 230),
            width=2 if i % 2 == 0 else 1,
        )

    spire = [
        (cx, cy - 36),
        (cx + 9, cy + 4),
        (cx + 15, cy + 28),
        (cx - 15, cy + 28),
        (cx - 9, cy + 4),
    ]
    draw.polygon(spire, fill=(238, 208, 138, 245), outline=(56, 32, 12, 255))
    # Turquoise arcane core diamond
    core = [(cx, cy - 16), (cx + 6, cy - 4), (cx, cy + 10), (cx - 6, cy - 4)]
    draw.polygon(core, fill=(104, 238, 228, 255))
    return seal


def draw_rotating_astrolabe(
    overlay: Image.Image,
    cx: int,
    cy: int,
    radii: list[int],
    angle_deg: float,
    alpha: int,
) -> None:
    if alpha <= 2:
        return
    draw = ImageDraw.Draw(overlay)
    gold_main = (218, 172, 76, alpha)
    gold_soft = (196, 152, 66, int(alpha * 0.65))
    for idx, rad in enumerate(radii):
        direction = 1.0 if idx % 2 == 0 else -1.0
        base_ang = angle_deg * direction * (1.0 + idx * 0.25)
        draw.arc([cx - rad, cy - rad, cx + rad, cy + rad], start=base_ang, end=base_ang + 115, fill=gold_main, width=2)
        draw.arc([cx - rad, cy - rad, cx + rad, cy + rad], start=base_ang + 180, end=base_ang + 295, fill=gold_main, width=2)
        if idx == 0:
            for tick in range(0, 360, 15):
                a = math.radians(tick + base_ang)
                r_in = rad - (10 if tick % 45 == 0 else 5)
                draw.line(
                    [(cx + rad * math.cos(a), cy + rad * math.sin(a)), (cx + r_in * math.cos(a), cy + r_in * math.sin(a))],
                    fill=gold_soft,
                    width=1,
                )


def draw_ember_motes(overlay: Image.Image, t_sec: float, count: int, seed_offset: int = 0, alpha_scale: float = 1.0) -> None:
    if alpha_scale <= 0.01:
        return
    draw = ImageDraw.Draw(overlay)
    rng = np.random.default_rng(1337 + seed_offset)
    xs = rng.uniform(80, WIDTH - 80, size=count)
    ys = rng.uniform(80, HEIGHT - 120, size=count)
    speeds = rng.uniform(14.0, 42.0, size=count)
    phases = rng.uniform(0.0, math.tau, size=count)
    radii = rng.uniform(1.8, 4.4, size=count)

    for i in range(count):
        px = (xs[i] + 28.0 * math.sin(t_sec * 0.8 + phases[i])) % WIDTH
        py = (ys[i] - t_sec * speeds[i]) % HEIGHT
        twinkle = 0.45 + 0.55 * math.sin(t_sec * 2.6 + phases[i])
        a = int(np.clip(175.0 * twinkle * alpha_scale, 0, 255))
        r = radii[i]
        draw.ellipse([px - r, py - r, px + r, py + r], fill=(255, 214, 128, a))


def draw_scrying_header(overlay: Image.Image, font: ImageFont.FreeTypeFont, alpha: int) -> None:
    if alpha <= 2:
        return
    draw = ImageDraw.Draw(overlay)
    x0, y0 = 56, 36
    tri = [(x0, y0 + 4), (x0 + 16, y0 + 13), (x0, y0 + 22)]
    draw.polygon(tri, fill=(176, 118, 48, alpha))
    draw.text(
        (x0 + 26, y0 + 1),
        'Scrying "ApprenticeMandate_Scroll_VIII.rune"',
        font=font,
        fill=(146, 98, 42, alpha),
    )


def apply_somersloop_glitch(base_rgb: np.ndarray, tiled_rgb: np.ndarray, frame_idx: int, rng: np.random.Generator) -> np.ndarray:
    """Create violent chromatic split + horizontal tear + 5x3 relic flashes echoing vanilla glitch."""
    rel = frame_idx - 1781
    # Alternate between full monolith closeup and 5x3 grid bursts
    use_tiled = (rel % 9) in (3, 4, 7)
    src = tiled_rgb if use_tiled else base_rgb
    out = src.copy()

    # Chromatic RGB horizontal channel displacement
    r_shift = int(rng.integers(-36, 37))
    b_shift = int(rng.integers(-36, 37))
    if r_shift != 0:
        out[:, :, 0] = np.roll(src[:, :, 0], r_shift, axis=1)
    if b_shift != 0:
        out[:, :, 2] = np.roll(src[:, :, 2], b_shift, axis=1)

    # Horizontal magenta / violet glitch slices
    num_slices = int(rng.integers(10, 24))
    for _ in range(num_slices):
        y0 = int(rng.integers(0, HEIGHT - 40))
        h = int(rng.integers(6, 38))
        shift = int(rng.integers(-180, 181))
        out[y0 : y0 + h] = np.roll(out[y0 : y0 + h], shift, axis=1)
        if rng.random() < 0.45:
            x0 = int(rng.integers(0, WIDTH - 320))
            w = int(rng.integers(90, 420))
            out[y0 : y0 + min(h, 12), x0 : min(WIDTH, x0 + w)] = np.array([232, 34, 218], dtype=np.uint8)

    return out


def make_tiled_glitch_plate(plate_05: Image.Image) -> np.ndarray:
    cols, rows = 5, 3
    cw = WIDTH // cols
    ch = HEIGHT // rows
    cell = plate_05.resize((cw, ch), Image.Resampling.BILINEAR)
    sheet = Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0))
    for r in range(rows):
        for c in range(cols):
            sheet.paste(cell, (c * cw, r * ch))
    return np.asarray(sheet, dtype=np.uint8)


def generate_qa_contact_sheets(video_path: Path, input_fps: int | None = None) -> None:
    in_args = ["-framerate", str(input_fps), "-i", str(video_path)] if input_fps else ["-i", str(video_path)]
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            *in_args,
            "-vf",
            "fps=1/4,scale=480:270,drawtext=text='%{pts\\:hms}':x=10:y=10:fontsize=24:fontcolor=yellow:box=1:boxcolor=black@0.65,tile=4x5",
            "-frames:v",
            "1",
            str(QA_CONTACT_PATH),
        ],
        check=True,
    )
    glitch_in = (
        ["-framerate", str(input_fps), "-ss", "58.0", "-t", "3.6", "-i", str(video_path)]
        if input_fps
        else ["-ss", "58.0", "-t", "3.6", "-i", str(video_path)]
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            *glitch_in,
            "-vf",
            "fps=5,scale=320:180,drawtext=text='%{pts\\:flt}':x=8:y=8:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.7,tile=6x3",
            "-frames:v",
            "1",
            str(QA_GLITCH_PATH),
        ],
        check=True,
    )


def export_img_sequence(
    src_video: Path,
    out_dir: Path,
    width: int = IMG_WIDTH,
    height: int = IMG_HEIGHT,
    fps: int = IMG_FPS,
    quality: int = 8,
    skip_qa: bool = False,
) -> int:
    """Export an ImgMedia JPEG sequence (frame_0000.jpg .. frame_1581.jpg) from an existing video."""
    if not src_video.exists():
        raise RuntimeError(f"Source video does not exist: {src_video}")
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob("*.jpg"):
        stale.unlink()

    target_frames = int(round((TOTAL_FRAMES / FPS) * fps))
    pattern = out_dir / "frame_%04d.jpg"
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(src_video),
        "-vf",
        f"fps={fps},scale={width}:{height}:flags=lanczos",
        "-frames:v",
        str(target_frames),
        "-q:v",
        str(quality),
        "-start_number",
        "0",
        str(pattern),
    ]
    subprocess.run(cmd, check=True)
    if not skip_qa:
        generate_qa_contact_sheets(pattern, input_fps=fps)
    return len(list(out_dir.glob("frame_*.jpg")))


def build_webm_encode_args(out_webm: Path) -> list[str]:
    """Return shared VP8 + silent Opus encoding flags required by UE5 WebMMedia."""
    return [
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libvpx",
        "-b:v",
        "4M",
        "-crf",
        "14",
        "-cpu-used",
        "2",
        "-pix_fmt",
        "yuv420p",
        "-g",
        "30",
        "-auto-alt-ref",
        "0",
        "-colorspace",
        "bt709",
        "-c:a",
        "libopus",
        "-b:a",
        "16k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-shortest",
        str(out_webm),
    ]


def transcode_to_webm(src_video: Path, out_webm: Path, skip_qa: bool = False) -> None:
    """Transcode an existing rendered intro video into VP8 + silent Opus WebM."""
    if not src_video.exists():
        raise RuntimeError(f"Source video does not exist: {src_video}")
    duration_sec = TOTAL_FRAMES / FPS
    out_webm.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(src_video),
        "-f",
        "lavfi",
        "-t",
        f"{duration_sec:.6f}",
        "-i",
        "anullsrc=channel_layout=stereo:sample_rate=48000",
        *build_webm_encode_args(out_webm),
    ]
    subprocess.run(cmd, check=True)
    if not skip_qa:
        generate_qa_contact_sheets(out_webm)


def build_video(out_webm: Path, skip_qa: bool = False, out_frames_dir: Path | None = None) -> None:
    font_serif_paths = [
        "/home/drakkhis/.local/share/fonts/windows/georgiab.ttf",
        "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
    ]
    font_serif_reg_paths = [
        "/home/drakkhis/.local/share/fonts/windows/georgia.ttf",
        "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/TTF/DejaVuSerif.ttf",
    ]
    font_mono_paths = [
        "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        "/usr/share/fonts/liberation/LiberationMono-Regular.ttf",
    ]

    font_mono_term = find_font(font_mono_paths, 26)
    font_scry_header = find_font(font_mono_paths, 22)
    font_title_lg = find_font(font_serif_paths, 58)
    font_title_md = find_font(font_serif_paths, 40)
    font_subtitle = find_font(font_serif_reg_paths, 34)
    font_plaque = find_font(font_serif_paths, 38)
    font_glitch = find_font(font_mono_paths, 42)

    plate_01 = load_plate("plate_01_crest.png")
    plate_02 = load_plate("plate_02_craft.png")
    plate_03 = load_plate("plate_03_automate.png")
    plate_04 = load_plate("plate_04_explore.png")
    plate_05 = load_plate("plate_05_somersloop_glitch.png")

    parchment_bg = make_parchment_canvas(plate_01)
    vignette = make_vignette_mask(strength=0.32)
    plate_05_rgb = np.asarray(plate_05, dtype=np.uint8)
    plate_05_tiled = make_tiled_glitch_plate(plate_05)

    plaque_vow1 = make_ironwood_plaque("I.   CRAFT", font_plaque)
    plaque_vow2 = make_ironwood_plaque("II.   AUTOMATE", font_plaque)
    plaque_vow3 = make_ironwood_plaque("III.   EXPLORE THE WILDS", font_plaque, width=680)
    guild_seal = make_guild_seal(164)

    duration_sec = TOTAL_FRAMES / FPS
    if out_frames_dir is not None:
        out_frames_dir.mkdir(parents=True, exist_ok=True)
        for stale in out_frames_dir.glob("*.jpg"):
            stale.unlink()
        pattern = out_frames_dir / "frame_%04d.jpg"
        target_frames = IMG_TOTAL_FRAMES
        ffmpeg_cmd = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{WIDTH}x{HEIGHT}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-vf",
            f"fps={IMG_FPS},scale={IMG_WIDTH}:{IMG_HEIGHT}:flags=lanczos",
            "-frames:v",
            str(target_frames),
            "-q:v",
            "8",
            "-start_number",
            "0",
            str(pattern),
        ]
    else:
        out_webm.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg_cmd = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{WIDTH}x{HEIGHT}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-f",
            "lavfi",
            "-t",
            f"{duration_sec:.6f}",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=48000",
            *build_webm_encode_args(out_webm),
        ]

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    rng = np.random.default_rng(2026)

    def compose_seal_and_plaque(overlay: Image.Image, plaque: Image.Image | None, seal_alpha: int) -> None:
        if seal_alpha > 2:
            if seal_alpha < 255:
                s = guild_seal.copy()
                r, g, b, a = s.split()
                a = a.point(lambda p: (p * seal_alpha) // 255)
                s = Image.merge("RGBA", (r, g, b, a))
            else:
                s = guild_seal
            overlay.alpha_composite(s, (46, HEIGHT - 188))
        if plaque is not None:
            px = (WIDTH - plaque.width) // 2
            py = HEIGHT - plaque.height - 26
            overlay.alpha_composite(plaque, (px, py))

    try:
        for f in range(TOTAL_FRAMES):
            t = f / FPS

            if f < 285:
                # 0.00s - 9.50s: Obsidian scrying mirror black, subtle pulsing arcane corner filigree after 8.0s
                frame = Image.new("RGB", (WIDTH, HEIGHT), (5, 6, 8))
                if t >= 8.0:
                    pulse = int(42 + 44 * (0.5 - 0.5 * math.cos((t - 8.0) * math.pi)))
                    ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
                    d = ImageDraw.Draw(ov)
                    d.rectangle([42, 38, WIDTH - 42, HEIGHT - 38], outline=(168, 122, 48, pulse), width=2)
                    draw_rotating_astrolabe(ov, WIDTH // 2, HEIGHT // 2, [210, 320], t * 14.0, alpha=pulse // 2)
                    frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
                rgb = np.asarray(frame, dtype=np.uint8)

            elif f < 495:
                # 9.50s - 16.50s: Lower-left gilded-amber rune-terminal boot text
                frame = Image.new("RGB", (WIDTH, HEIGHT), (5, 6, 8))
                draw = ImageDraw.Draw(frame)
                cursor_on = (f // 10) % 2 == 0
                cur = "_" if cursor_on else " "
                if t < 15.50:
                    pct = int(min(100, max(1, round(((t - 9.50) / 6.00) * 100.0))))
                    line = f'> Unsealing "ApprenticeMandate_Scroll_VIII.rune"...{pct}%{cur}'
                    draw.text((48, HEIGHT - 72), line, font=font_mono_term, fill=(214, 162, 68))
                else:
                    draw.text((48, HEIGHT - 106), '> Unsealing "ApprenticeMandate_Scroll_VIII.rune"...100%', font=font_mono_term, fill=(192, 146, 62))
                    draw.text((48, HEIGHT - 68), f"> Grimoire Unsealed.{cur}", font=font_mono_term, fill=(242, 206, 118))
                rgb = np.asarray(frame, dtype=np.uint8)

            elif f < 570:
                # 16.50s - 19.00s: Dark transition hold
                rgb = np.full((HEIGHT, WIDTH, 3), 6, dtype=np.uint8)

            elif f < 606:
                # 19.00s - 20.20s: Soft warm parchment fade-in + top-left scrying header
                p = (t - 19.00) / 1.20
                fade = min(1.0, max(0.0, p))
                ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
                draw_scrying_header(ov, font_scry_header, int(215 * fade))
                base = Image.blend(Image.new("RGB", (WIDTH, HEIGHT), (6, 7, 9)), parchment_bg, fade)
                composed = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
                rgb = np.clip(np.asarray(composed, dtype=np.float32) * vignette, 0, 255).astype(np.uint8)

            elif f < 804:
                # 20.20s - 26.80s: Title Splash (Plate 01 Crest + THE ARCANE GUILD + GRAND SPIRE COMMISSION)
                u = (t - 20.20) / (26.80 - 20.20)
                fade_in = min(1.0, (t - 20.20) / 0.55)
                base_p1 = ken_burns_crop(plate_01, zoom=1.00 + 0.05 * u)
                if fade_in < 1.0:
                    base_p1 = Image.blend(parchment_bg, base_p1, fade_in)

                ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
                draw_scrying_header(ov, font_scry_header, int(210 * (1.0 - 0.5 * u)))
                draw_rotating_astrolabe(ov, WIDTH // 2, HEIGHT // 2, [345, 425], t * 9.0, alpha=int(135 * fade_in))
                draw_ember_motes(ov, t, count=36, seed_offset=1, alpha_scale=fade_in)

                d = ImageDraw.Draw(ov)
                text_alpha = int(255 * min(1.0, max(0.0, (t - 20.35) / 0.50)))
                if text_alpha > 4:
                    # Top ceremonial ribbon banner for THE ARCANE GUILD
                    d.rectangle([380, 16, WIDTH - 380, 102], fill=(28, 19, 13, int(214 * text_alpha / 255)))
                    d.rectangle([380, 16, WIDTH - 380, 102], outline=(212, 168, 78, text_alpha), width=2)
                    draw_centered_text(
                        d,
                        24,
                        "THE ARCANE GUILD",
                        font_title_lg,
                        fill=(248, 224, 158, text_alpha),
                        shadow=(8, 4, 2, text_alpha),
                    )
                    # Bottom ceremonial banner for GRAND SPIRE COMMISSION
                    d.rectangle([420, HEIGHT - 122, WIDTH - 420, HEIGHT - 34], fill=(28, 19, 13, int(214 * text_alpha / 255)))
                    d.rectangle([420, HEIGHT - 122, WIDTH - 420, HEIGHT - 34], outline=(212, 168, 78, text_alpha), width=2)
                    d.line([(460, HEIGHT - 134), (WIDTH - 460, HEIGHT - 134)], fill=(194, 146, 62, text_alpha), width=2)
                    draw_centered_text(
                        d,
                        HEIGHT - 102,
                        "GRAND SPIRE COMMISSION",
                        font_title_md,
                        fill=(238, 212, 148, text_alpha),
                        shadow=(8, 4, 2, text_alpha),
                    )

                composed = Image.alpha_composite(base_p1.convert("RGBA"), ov).convert("RGB")
                rgb = np.clip(np.asarray(composed, dtype=np.float32) * vignette, 0, 255).astype(np.uint8)

            elif f < 960:
                # 26.80s - 32.00s: Vows Preamble (Parchment drafting table + THREE SACRED VOWS OF THE APPRENTICE)
                u = (t - 26.80) / (32.00 - 26.80)
                fade = min(1.0, (t - 26.80) / 0.55)
                base = Image.blend(plate_01, parchment_bg, fade)

                ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
                # Expanding golden compass rings
                ring_a = int(175 * fade)
                draw_rotating_astrolabe(
                    ov,
                    WIDTH // 2,
                    HEIGHT // 2,
                    [int(160 + 60 * u), int(275 + 95 * u), int(410 + 70 * u)],
                    t * 11.0,
                    alpha=ring_a,
                )
                draw_ember_motes(ov, t, count=24, seed_offset=2, alpha_scale=0.65 * fade)

                seal_alpha = int(255 * min(1.0, max(0.0, (t - 27.6) / 0.6)))
                compose_seal_and_plaque(ov, None, seal_alpha)

                d = ImageDraw.Draw(ov)
                text_a = int(255 * min(1.0, max(0.0, (t - 27.15) / 0.50)))
                d.line([(410, 442), (WIDTH - 410, 442)], fill=(176, 130, 52, text_a), width=3)
                d.line([(470, 620), (WIDTH - 470, 620)], fill=(176, 130, 52, text_a), width=3)
                draw_centered_text(
                    d,
                    472,
                    "THREE SACRED VOWS OF THE APPRENTICE",
                    font_title_md,
                    fill=(42, 26, 14, text_a),
                    shadow=(250, 236, 200, int(text_a * 0.75)),
                    shadow_offset=(1, 2),
                )
                draw_centered_text(
                    d,
                    548,
                    "Craft   •   Automate   •   Explore the Wilds",
                    font_subtitle,
                    fill=(112, 74, 30, text_a),
                    shadow=(250, 236, 200, int(text_a * 0.65)),
                    shadow_offset=(1, 1),
                )

                composed = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
                rgb = np.clip(np.asarray(composed, dtype=np.float32) * vignette, 0, 255).astype(np.uint8)

            elif f < 1170:
                # 32.00s - 39.00s: Vow I: CRAFT
                u = (t - 32.00) / (39.00 - 32.00)
                fade = min(1.0, (t - 32.00) / 0.55)
                p2 = ken_burns_crop(plate_02, zoom=1.01 + 0.06 * u, pan_x=-0.15 + 0.30 * u, pan_y=-0.05)
                base = Image.blend(parchment_bg, p2, fade) if fade < 1.0 else p2

                ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
                draw_rotating_astrolabe(ov, WIDTH // 2, 470, [360, 450], t * 6.5, alpha=70)
                draw_ember_motes(ov, t, count=30, seed_offset=3, alpha_scale=0.85 * fade)
                compose_seal_and_plaque(ov, plaque_vow1, 255)
                composed = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
                rgb = np.clip(np.asarray(composed, dtype=np.float32) * vignette, 0, 255).astype(np.uint8)

            elif f < 1404:
                # 39.00s - 46.80s: Vow II: AUTOMATE
                u = (t - 39.00) / (46.80 - 39.00)
                fade = min(1.0, (t - 39.00) / 0.55)
                p3 = ken_burns_crop(plate_03, zoom=1.05, pan_x=-0.65 + 1.30 * u, pan_y=-0.04)
                if fade < 1.0:
                    prev_p2 = ken_burns_crop(plate_02, zoom=1.07, pan_x=0.15, pan_y=-0.05)
                    base = Image.blend(prev_p2, p3, fade)
                else:
                    base = p3

                ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
                draw_rotating_astrolabe(ov, WIDTH // 2, 450, [385], -t * 7.5, alpha=58)
                draw_ember_motes(ov, t, count=32, seed_offset=4, alpha_scale=0.90)
                compose_seal_and_plaque(ov, plaque_vow2, 255)
                composed = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
                rgb = np.clip(np.asarray(composed, dtype=np.float32) * vignette, 0, 255).astype(np.uint8)

            elif f < 1781:
                # 46.80s - 59.35s: Vow III: EXPLORE THE WILDS (push toward alien relic right-of-center)
                u = (t - 46.80) / (59.35 - 46.80)
                fade = min(1.0, (t - 46.80) / 0.60)
                p4 = ken_burns_crop(plate_04, zoom=1.00 + 0.14 * u, pan_x=0.65 * u, pan_y=0.22 * u)
                if fade < 1.0:
                    prev_p3 = ken_burns_crop(plate_03, zoom=1.05, pan_x=0.65, pan_y=-0.04)
                    base = Image.blend(prev_p3, p4, fade)
                else:
                    base = p4

                ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
                draw_ember_motes(ov, t, count=28, seed_offset=5, alpha_scale=0.80)
                compose_seal_and_plaque(ov, plaque_vow3, 255)
                composed = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
                rgb = np.clip(np.asarray(composed, dtype=np.float32) * vignette, 0, 255).astype(np.uint8)

                # From 58.90s - 59.35s, inject escalating 1-2 frame chromatic tear flickers
                if t >= 58.90 and (f % 3 != 1):
                    rgb = rgb.copy()
                    rgb[:, :, 0] = np.roll(rgb[:, :, 0], int(rng.integers(-22, 23)), axis=1)
                    rgb[:, :, 2] = np.roll(rgb[:, :, 2], int(rng.integers(-22, 23)), axis=1)
                    for _ in range(4):
                        y0 = int(rng.integers(0, HEIGHT - 28))
                        h = int(rng.integers(6, 22))
                        rgb[y0 : y0 + h] = np.roll(rgb[y0 : y0 + h], int(rng.integers(-90, 91)), axis=1)

            elif f < 1841:
                # 59.35s - 61.35s: Alien Somersloop Glitch (H E A R   O U R   S O N G)
                glitch_rgb = apply_somersloop_glitch(plate_05_rgb, plate_05_tiled, f, rng)
                img_g = Image.fromarray(glitch_rgb, mode="RGB").convert("RGBA")
                ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                jx = int(rng.integers(-12, 13))
                jy = int(rng.integers(-6, 7))
                banner_y = HEIGHT - 154 + jy
                d.rectangle([0, banner_y - 10, WIDTH, banner_y + 62], fill=(24, 0, 28, 185))
                draw_centered_text(
                    d,
                    banner_y + 4,
                    "H E A R   O U R   S O N G",
                    font_glitch,
                    fill=(255, 226, 255, 255),
                    shadow=(255, 24, 212, 245),
                    shadow_offset=(jx // 2 + 4, 2),
                )
                rgb = np.asarray(Image.alpha_composite(img_g, ov).convert("RGB"), dtype=np.uint8)

            else:
                # 61.35s - 65.933s: Calm return to Guild Crest & smooth fade-to-black (64.5s -> 65.933s)
                u = (t - 61.35) / (65.9333 - 61.35)
                base = ken_burns_crop(plate_01, zoom=1.02 - 0.02 * u)
                ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
                draw_rotating_astrolabe(ov, WIDTH // 2, HEIGHT // 2, [345], t * 6.0, alpha=110)
                d = ImageDraw.Draw(ov)
                d.rectangle([340, 16, WIDTH - 340, 102], fill=(28, 19, 13, 212))
                d.rectangle([340, 16, WIDTH - 340, 102], outline=(212, 168, 78, 255), width=2)
                draw_centered_text(
                    d,
                    32,
                    "ORDER OF THE ARCANE SPIRE",
                    font_title_md,
                    fill=(248, 224, 158, 255),
                    shadow=(8, 4, 2, 240),
                )
                d.rectangle([280, HEIGHT - 118, WIDTH - 280, HEIGHT - 34], fill=(28, 19, 13, 212))
                d.rectangle([280, HEIGHT - 118, WIDTH - 280, HEIGHT - 34], outline=(212, 168, 78, 255), width=2)
                draw_centered_text(
                    d,
                    HEIGHT - 94,
                    "MASTER ALDRIC THANKS YOU FOR YOUR DILIGENCE.",
                    font_subtitle,
                    fill=(240, 216, 156, 255),
                    shadow=(8, 4, 2, 240),
                )
                composed = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
                fade_out = 1.0
                if t >= 64.50:
                    fade_out = max(0.0, 1.0 - (t - 64.50) / (65.9333 - 64.50))
                rgb = np.clip(np.asarray(composed, dtype=np.float32) * vignette * fade_out, 0, 255).astype(np.uint8)

            proc.stdin.write(rgb.tobytes())
    finally:
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {ret}")

    if not skip_qa:
        if out_frames_dir is not None:
            generate_qa_contact_sheets(out_frames_dir / "frame_%04d.jpg", input_fps=IMG_FPS)
        else:
            generate_qa_contact_sheets(out_webm)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build FantisFactory custom cockpit intro media (ImgMedia JPEG sequence or WebM).")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_WEBM, help="Output WebM path")
    parser.add_argument("--out-frames", type=Path, default=DEFAULT_OUT_FRAMES_DIR, help="Output ImgMedia JPEG sequence directory")
    parser.add_argument("--export-frames-from", type=Path, default=None, help="Export 960x540@24fps JPEG sequence from existing video")
    parser.add_argument("--direct-frames", action="store_true", help="Render frames directly from source plates into --out-frames")
    parser.add_argument("--transcode-from", type=Path, default=None, help="Transcode existing MP4/video directly to WebM")
    parser.add_argument("--quality", type=int, default=8, help="ffmpeg -q:v JPEG quality for ImgMedia frames (lower = higher quality)")
    parser.add_argument("--skip-qa", action="store_true", help="Skip generating QA contact sheets")
    args = parser.parse_args()

    if args.export_frames_from is not None:
        count = export_img_sequence(
            args.export_frames_from,
            args.out_frames,
            quality=args.quality,
            skip_qa=args.skip_qa,
        )
        print(f"Exported {count} ImgMedia frames -> {args.out_frames}")
    elif args.direct_frames:
        build_video(args.out, skip_qa=args.skip_qa, out_frames_dir=args.out_frames)
        print(f"Built custom ImgMedia frame sequence -> {args.out_frames}")
    elif args.transcode_from is not None:
        transcode_to_webm(args.transcode_from, args.out, skip_qa=args.skip_qa)
        print(f"Built custom intro video -> {args.out}")
    else:
        build_video(args.out, skip_qa=args.skip_qa)
        print(f"Built custom intro video -> {args.out}")
    if not args.skip_qa:
        print(f"QA contact sheet -> {QA_CONTACT_PATH}")
        print(f"QA glitch sheet  -> {QA_GLITCH_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
