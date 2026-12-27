#!/usr/bin/env python3
"""Edit a Spire of Ascension gameplay screencast into a FantisFactory preview video.

Produces a 1920x1080@60fps master MP4 and a <10 MB Discord-ready MP4 from the
raw 2560x1440@60fps silent gameplay recording, adding Arcane Guild title/end cards,
cinema letterboxing, lower-third captions, and frame-locked music + SFX audio.
"""

from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_INPUT = Path("/home/drakkhis/Videos/Screencasts/Screencast_20261206_192140.webm")
DEFAULT_MASTER_OUT = Path("/home/drakkhis/Videos/Screencasts/FantisFactory_SpireOfAscension_Preview_1080p60.mp4")
DEFAULT_DISCORD_OUT = Path("/home/drakkhis/Videos/Screencasts/FantisFactory_SpireOfAscension_Preview_Discord.mp4")

CREST_PATH = REPO_ROOT / "assets" / "video" / "spire_slides" / "ue_layers" / "T_FF_Slide_AscensionCrest.png"
PARCHMENT_PATH = REPO_ROOT / "assets" / "video" / "spire_slides" / "ue_layers" / "T_FF_Slide_ParchmentCanvas.png"
MUSIC_PATH = REPO_ROOT / "assets" / "audio" / "boombox_mastered" / "SW_FF_Tape_Medieval_03.wav"
SFX_PLACE_PATH = REPO_ROOT / "assets" / "audio" / "sfx_mastered" / "Machines" / "SW_FF_Study_Complete.wav"
SFX_BIFROST_PATH = REPO_ROOT / "assets" / "audio" / "sfx_mastered" / "Machines" / "SW_FF_Bifrost_Ascension.wav"
SFX_BELL_PATH = REPO_ROOT / "assets" / "audio" / "sfx_mastered" / "Keep" / "SW_FF_Keep_GuildBell.wav"

WIDTH = 1920
HEIGHT = 1080
SAMPLE_RATE = 48000

TOP_BAR_H = 84
BOT_BAR_H = 88

# Exact verified timeline constants matching Screencast_20261206_192140.webm
TITLE_DUR = 2.80
XFADE1_DUR = 0.50
CLIP1_SRC_START = 9.70
CLIP1_SRC_END = 11.50
XFADE2_DUR = 0.25
CLIP2_SRC_START = 12.35
CLIP2_SRC_END = 26.20
CLIP2_SPEED = 2.15
CLIP3_SRC_START = 26.20
CLIP3_SRC_END = 43.00
XFADE3_DUR = 0.65
TOTAL_DURATION = 30.50

BOLD_FONT_CANDIDATES = (
    "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/noto/NotoSerif-Bold.ttf",
)
REG_FONT_CANDIDATES = (
    "/usr/share/fonts/TTF/DejaVuSerif.ttf",
    "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/noto/NotoSerif-Regular.ttf",
)


def find_font(candidates: Sequence[str], size: int) -> ImageFont.FreeTypeFont:
    for path_str in candidates:
        p = Path(path_str)
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    raise RuntimeError(f"Missing required serif font from candidates: {list(candidates)}")


def measure_tracked_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, tracking: int) -> float:
    total = 0.0
    for idx, ch in enumerate(text):
        total += draw.textlength(ch, font=font)
        if idx + 1 < len(text):
            total += tracking
    return total


def draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    center_xy: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    tracking: int = 0,
    anchor: str = "mm",
) -> None:
    """Draw serif text with optional letter spacing centered or left-aligned."""
    total_w = measure_tracked_text(draw, text, font, tracking)
    if anchor.startswith("m"):
        cur_x = center_xy[0] - total_w * 0.5
    else:
        cur_x = center_xy[0]
    y = center_xy[1]
    for ch in text:
        draw.text((cur_x, y), ch, font=font, fill=fill, anchor="lm")
        cur_x += draw.textlength(ch, font=font) + tracking


def prepare_crest_cutout(size: int) -> Image.Image:
    """Load Ascension Crest and softly feather near-white matte background to transparent."""
    raw = Image.open(CREST_PATH).convert("RGBA")
    arr = np.asarray(raw, dtype=np.float32)
    rgb = arr[:, :, :3]
    lum = rgb.mean(axis=2)
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    # Neutral white exterior pixels become transparent while metallic gold/cyan inks stay crisp.
    bg_alpha = np.clip((248.0 - lum) / 26.0 + sat / 18.0, 0.0, 1.0)
    arr[:, :, 3] = np.minimum(arr[:, :, 3], (bg_alpha * 255.0))
    clean = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    return clean.resize((size, size), Image.Resampling.LANCZOS)


def make_title_card(out_path: Path) -> None:
    """Render dark obsidian Arcane Guild opening title card at 1920x1080."""
    y = np.linspace(-1.0, 1.0, HEIGHT, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, WIDTH, dtype=np.float32)[None, :]
    r2 = (x * x) * 0.85 + (y * y) * 1.15
    radial = np.exp(-r2 * 2.1)
    warm_glow = np.exp(-((x * 1.1) ** 2 + ((y + 0.14) * 1.6) ** 2) * 3.8)

    base = np.zeros((HEIGHT, WIDTH, 3), dtype=np.float32)
    base[:, :, 0] = 10.0 + 18.0 * radial + 38.0 * warm_glow
    base[:, :, 1] = 13.0 + 22.0 * radial + 28.0 * warm_glow
    base[:, :, 2] = 22.0 + 36.0 * radial + 14.0 * warm_glow
    canvas = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    draw = ImageDraw.Draw(canvas)
    gold = (214, 174, 92, 235)
    dim_gold = (158, 124, 58, 130)
    ivory = (242, 234, 214, 235)
    draw.rectangle([48, 42, WIDTH - 48, HEIGHT - 42], outline=dim_gold, width=2)
    draw.rectangle([62, 56, WIDTH - 62, HEIGHT - 56], outline=(185, 148, 76, 90), width=1)
    for cx, cy in ((48, 42), (WIDTH - 48, 42), (48, HEIGHT - 42), (WIDTH - 48, HEIGHT - 42)):
        draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(214, 174, 92, 200))

    crest = prepare_crest_cutout(430)
    glow_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    crest_alpha = crest.split()[3]
    halo = Image.new("RGBA", crest.size, (226, 178, 86, 95))
    halo.putalpha(crest_alpha)
    crest_pos = (WIDTH // 2 - crest.width // 2, 135)
    glow_layer.paste(halo, crest_pos)
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=22))
    canvas = Image.alpha_composite(canvas, glow_layer)
    canvas.paste(crest, crest_pos, crest)

    draw = ImageDraw.Draw(canvas)
    title_font = find_font(BOLD_FONT_CANDIDATES, 84)
    sub_font = find_font(REG_FONT_CANDIDATES, 34)
    draw_tracked_text(draw, (WIDTH * 0.5, 650.0), "FANTISFACTORY", title_font, gold, tracking=14, anchor="mm")
    draw.line([(WIDTH // 2 - 280, 725), (WIDTH // 2 + 280, 725)], fill=dim_gold, width=2)
    draw_tracked_text(
        draw,
        (WIDTH * 0.5, 785.0),
        "THE SPIRE OF ASCENSION",
        sub_font,
        ivory,
        tracking=8,
        anchor="mm",
    )

    canvas.convert("RGB").save(out_path, format="PNG")


def make_end_card(out_path: Path) -> None:
    """Render illuminated parchment closing card matching FantisFactory's vellum style."""
    parchment = Image.open(PARCHMENT_PATH).convert("RGB").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    canvas = parchment.convert("RGBA")
    draw = ImageDraw.Draw(canvas)

    gold_border = (166, 122, 48, 210)
    ink_border = (78, 54, 30, 170)
    draw.rectangle([42, 36, WIDTH - 42, HEIGHT - 36], outline=gold_border, width=3)
    draw.rectangle([54, 48, WIDTH - 54, HEIGHT - 48], outline=ink_border, width=1)
    for cx, cy in ((42, 36), (WIDTH - 42, 36), (42, HEIGHT - 36), (WIDTH - 42, HEIGHT - 36)):
        draw.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=(228, 198, 142, 230), outline=gold_border, width=2)

    crest = prepare_crest_cutout(370)
    crest_pos = (WIDTH // 2 - crest.width // 2, 130)
    canvas.paste(crest, crest_pos, crest)

    draw = ImageDraw.Draw(canvas)
    title_font = find_font(BOLD_FONT_CANDIDATES, 82)
    sub_font = find_font(REG_FONT_CANDIDATES, 34)
    tag_font = find_font(BOLD_FONT_CANDIDATES, 24)
    dark_ink = (48, 34, 20, 245)
    bronze = (128, 86, 26, 235)
    muted_ink = (88, 64, 38, 225)

    draw_tracked_text(draw, (WIDTH * 0.5, 585.0), "FANTISFACTORY", title_font, dark_ink, tracking=12, anchor="mm")
    draw.line([(WIDTH // 2 - 330, 652), (WIDTH // 2 + 330, 652)], fill=gold_border, width=2)
    draw_tracked_text(
        draw,
        (WIDTH * 0.5, 712.0),
        "Total Fantasy Overhaul Mod for Satisfactory 1.2+",
        sub_font,
        bronze,
        tracking=2,
        anchor="mm",
    )
    draw_tracked_text(
        draw,
        (WIDTH * 0.5, 810.0),
        "MEDIEVAL CRAFT   •   CLOCKWORK & STEAM   •   HIGH ARCANE MAGIC",
        tag_font,
        muted_ink,
        tracking=4,
        anchor="mm",
    )

    canvas.convert("RGB").save(out_path, format="PNG")


def make_letterbox_overlay(out_path: Path) -> None:
    """Create cinema matte bars with subtle antique gold inner hairlines."""
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, WIDTH, TOP_BAR_H - 1], fill=(0, 0, 0, 255))
    draw.rectangle([0, HEIGHT - BOT_BAR_H, WIDTH, HEIGHT], fill=(0, 0, 0, 255))
    hairline = (196, 158, 84, 150)
    draw.line([(0, TOP_BAR_H - 1), (WIDTH, TOP_BAR_H - 1)], fill=hairline, width=1)
    draw.line([(0, HEIGHT - BOT_BAR_H), (WIDTH, HEIGHT - BOT_BAR_H)], fill=hairline, width=1)
    img.save(out_path, format="PNG")


def make_lower_third_caption(out_path: Path, title_text: str, subtitle_text: str) -> None:
    """Create crisp bottom-left serif callout positioned cleanly above the lower cinema bar."""
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    box_x0, box_y0 = 78, HEIGHT - BOT_BAR_H - 118
    box_w, box_h = 740, 96

    pill = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    px = np.linspace(0.0, 1.0, box_w, dtype=np.float32)[None, :]
    fade_x = np.clip((1.0 - px) / 0.35, 0.0, 1.0)
    bg_arr = np.zeros((box_h, box_w, 4), dtype=np.uint8)
    bg_arr[:, :, 0] = 10
    bg_arr[:, :, 1] = 12
    bg_arr[:, :, 2] = 18
    bg_arr[:, :, 3] = (fade_x * 185.0).astype(np.uint8)
    pill = Image.fromarray(bg_arr, mode="RGBA")
    img.paste(pill, (box_x0, box_y0), pill)

    draw = ImageDraw.Draw(img)
    draw.rectangle([box_x0, box_y0 + 12, box_x0 + 5, box_y0 + box_h - 12], fill=(224, 182, 92, 245))
    head_font = find_font(BOLD_FONT_CANDIDATES, 32)
    sub_font = find_font(REG_FONT_CANDIDATES, 22)
    draw_tracked_text(
        draw,
        (box_x0 + 26.0, box_y0 + 34.0),
        title_text,
        head_font,
        (236, 198, 114, 250),
        tracking=4,
        anchor="lm",
    )
    draw_tracked_text(
        draw,
        (box_x0 + 26.0, box_y0 + 70.0),
        subtitle_text,
        sub_font,
        (240, 235, 222, 235),
        tracking=1,
        anchor="lm",
    )
    img.save(out_path, format="PNG")


def read_wav_float32_stereo(path: Path) -> np.ndarray:
    """Load PCM16 WAV (mono or stereo) as float32 stereo (N, 2) resampled check."""
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        if sr != SAMPLE_RATE or sampwidth != 2:
            raise RuntimeError(f"Expected 48kHz PCM16 WAV for {path}, got sr={sr}, width={sampwidth}")
        raw = wf.readframes(wf.getnframes())
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 1:
        stereo = np.stack([data, data], axis=1)
    elif ch == 2:
        stereo = data.reshape(-1, 2)
    else:
        raise RuntimeError(f"Unsupported channel count {ch} in {path}")
    return stereo


def db_to_lin(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def synthesize_master_audio(out_wav: Path, total_sec: float, bifrost_impact_hit_sec: float, place_sec: float, end_bell_sec: float) -> None:
    """Build frame-locked 48kHz stereo music + SFX mix."""
    n_samples = int(round(total_sec * SAMPLE_RATE))
    t = np.arange(n_samples, dtype=np.float32) / SAMPLE_RATE

    # 1. Medieval tavern/guild lute music bed cleanly contoured around the Bifrost blast
    music = read_wav_float32_stereo(MUSIC_PATH)
    # Trim any quiet 1.5 s intro tail so melody enters smoothly over the title card
    music_offset = int(0.8 * SAMPLE_RATE)
    music_slice = music[music_offset : music_offset + n_samples]
    if len(music_slice) < n_samples:
        music_slice = np.pad(music_slice, ((0, n_samples - len(music_slice)), (0, 0)))

    # Smooth piecewise envelope in linear gain
    env_times = np.array(
        [0.0, 1.4, 3.3, 10.4, 11.1, 24.0, 25.4, total_sec - 1.6, total_sec],
        dtype=np.float32,
    )
    env_gains = np.array(
        [0.0, db_to_lin(-11.5), db_to_lin(-9.0), db_to_lin(-9.0), db_to_lin(-16.5), db_to_lin(-16.0), db_to_lin(-9.5), db_to_lin(-11.0), 0.0],
        dtype=np.float32,
    )
    music_env = np.interp(t, env_times, env_gains)[:, None]
    mix = music_slice * music_env

    def mix_sfx(sfx: np.ndarray, start_sec: float, gain_db: float, fade_out_tail_sec: float = 0.0, haas_ms: float = 0.0) -> None:
        start_idx = max(0, int(round(start_sec * SAMPLE_RATE)))
        avail = n_samples - start_idx
        if avail <= 0:
            return
        clip = sfx[:avail].copy()
        if fade_out_tail_sec > 0.0:
            tail_n = min(len(clip), int(round(fade_out_tail_sec * SAMPLE_RATE)))
            if tail_n > 0:
                clip[-tail_n:] *= np.linspace(1.0, 0.0, tail_n, dtype=np.float32)[:, None]
        gain = db_to_lin(gain_db)
        mix[start_idx : start_idx + len(clip)] += clip * gain
        if haas_ms > 0.0:
            shift = int(round((haas_ms * 0.001) * SAMPLE_RATE))
            if shift > 0 and start_idx + shift < n_samples:
                wet_avail = n_samples - (start_idx + shift)
                wet = clip[:wet_avail].copy()
                # Cross-channel delayed shimmer for wide theatrical stereo soundstage
                wet_wide = np.stack([wet[:, 1] * 0.85, wet[:, 0]], axis=1) * db_to_lin(gain_db - 8.0)
                mix[start_idx + shift : start_idx + shift + len(wet_wide)] += wet_wide

    place_sfx = read_wav_float32_stereo(SFX_PLACE_PATH)
    mix_sfx(place_sfx, place_sec, gain_db=-8.5, haas_ms=6.0)

    bifrost_sfx = read_wav_float32_stereo(SFX_BIFROST_PATH)
    # SW_FF_Bifrost_Ascension hits full skyward roar at ~2.05 s; anchor Ignition at impact - 2.05 s
    bifrost_start_sec = max(0.0, bifrost_impact_hit_sec - 2.05)
    mix_sfx(bifrost_sfx, bifrost_start_sec, gain_db=-0.5, fade_out_tail_sec=1.5, haas_ms=9.0)

    bell_sfx = read_wav_float32_stereo(SFX_BELL_PATH)
    mix_sfx(bell_sfx, end_bell_sec, gain_db=-8.0, fade_out_tail_sec=1.2, haas_ms=11.0)

    # Smooth brickwall-safe soft-knee limiter (-1.0 dBTP max)
    peak = float(np.max(np.abs(mix)))
    if peak > 0.89:
        mix = np.tanh(mix / (peak + 1e-6) * 1.15) * (0.89 / math.tanh(1.15))

    pcm16 = np.clip(mix * 32767.0, -32768.0, 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm16.tobytes())


def run_cmd(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\nSTDERR:\n{proc.stderr}")


def probe_duration_sec(media_path: Path) -> float:
    """Return exact container/stream duration in seconds via ffprobe."""
    proc = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    return float(proc.stdout.strip())


def build_preview_video(
    input_webm: Path,
    master_out: Path,
    discord_out: Path,
    qa_grid_out: Path | None = None,
) -> None:
    if not input_webm.exists():
        raise FileNotFoundError(f"Missing input screencast: {input_webm}")

    master_out.parent.mkdir(parents=True, exist_ok=True)
    discord_out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ff_preview_build_") as tmp_str:
        tmp = Path(tmp_str)
        title_png = tmp / "title_card.png"
        end_png = tmp / "end_card.png"
        letterbox_png = tmp / "letterbox_frame.png"
        cap_build_png = tmp / "caption_build.png"
        cap_sky_png = tmp / "caption_sky.png"
        raw_audio_wav = tmp / "master_audio_raw.wav"
        norm_audio_wav = tmp / "master_audio.wav"

        seg0_title_mp4 = tmp / "seg0_title.mp4"
        seg1_place_mp4 = tmp / "seg1_place.mp4"
        seg2_main_mp4 = tmp / "seg2_main.mp4"
        seg3_end_mp4 = tmp / "seg3_end.mp4"

        make_title_card(title_png)
        make_end_card(end_png)
        make_letterbox_overlay(letterbox_png)
        make_lower_third_caption(cap_build_png, "SPIRE OF ASCENSION", "Phase 1 Construction")
        make_lower_third_caption(cap_sky_png, "CELESTIAL RUNIC CIRCLE", "Grows With Every Ascension Phase")

        # Stage A: Render static title card (2.80s @ 60fps)
        run_cmd(
            [
                "ffmpeg", "-y",
                "-loop", "1", "-framerate", "60", "-t", f"{TITLE_DUR:.4f}", "-i", str(title_png),
                "-vf", "scale=1920:1080:flags=lanczos,fps=60,format=yuv420p",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10",
                str(seg0_title_mp4),
            ]
        )

        # Stage B: Decode gameplay screencast ONCE linearly with frame-accurate trim -> clip1 & build+hero main
        grade = "scale=1920:1080:flags=lanczos,fps=60,eq=contrast=1.05:brightness=0.01:saturation=1.10,vignette=PI/6"
        clip1_filter = (
            f"[0:v]trim=start={CLIP1_SRC_START:.3f}:end={CLIP1_SRC_END:.3f},setpts=PTS-STARTPTS,{grade}[c1];"
            "[1:v]format=rgba[lb];"
            "[c1][lb]overlay=0:0,format=yuv420p[out]"
        )
        run_cmd(
            [
                "ffmpeg", "-y",
                "-i", str(input_webm),
                "-i", str(letterbox_png),
                "-filter_complex", clip1_filter,
                "-map", "[out]",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10",
                str(seg1_place_mp4),
            ]
        )

        clip2_expected = (CLIP2_SRC_END - CLIP2_SRC_START) / CLIP2_SPEED
        clip3_expected = CLIP3_SRC_END - CLIP3_SRC_START
        main_expected_dur = clip2_expected + clip3_expected
        cap_build_s, cap_build_e = 0.75, 5.05
        cap_sky_s, cap_sky_e = clip2_expected + 4.70, clip2_expected + 9.00
        main_filter = ";".join(
            [
                "[0:v]split=2[s2][s3]",
                f"[s2]trim=start={CLIP2_SRC_START:.3f}:end={CLIP2_SRC_END:.3f},setpts=(PTS-STARTPTS)/{CLIP2_SPEED:.6f},{grade}[c2]",
                f"[s3]trim=start={CLIP3_SRC_START:.3f}:end={CLIP3_SRC_END:.3f},setpts=PTS-STARTPTS,{grade}[c3]",
                "[c2][c3]concat=n=2:v=1:a=0[raw]",
                "[1:v]format=rgba[lb]",
                "[raw][lb]overlay=0:0[lb_v]",
                f"[2:v]format=rgba,fade=t=in:st={cap_build_s:.2f}:d=0.40:alpha=1,fade=t=out:st={cap_build_e - 0.45:.2f}:d=0.45:alpha=1[cb]",
                f"[3:v]format=rgba,fade=t=in:st={cap_sky_s:.2f}:d=0.40:alpha=1,fade=t=out:st={cap_sky_e - 0.45:.2f}:d=0.45:alpha=1[cs]",
                f"[lb_v][cb]overlay=0:0:enable='between(t,{cap_build_s:.2f},{cap_build_e:.2f})':shortest=1[v_cb]",
                f"[v_cb][cs]overlay=0:0:enable='between(t,{cap_sky_s:.2f},{cap_sky_e:.2f})':shortest=1,fps=60,format=yuv420p[out]",
            ]
        )
        run_cmd(
            [
                "ffmpeg", "-y",
                "-i", str(input_webm),
                "-i", str(letterbox_png),
                "-loop", "1", "-framerate", "60", "-t", f"{main_expected_dur + 1.0:.3f}", "-i", str(cap_build_png),
                "-loop", "1", "-framerate", "60", "-t", f"{main_expected_dur + 1.0:.3f}", "-i", str(cap_sky_png),
                "-filter_complex", main_filter,
                "-map", "[out]",
                "-t", f"{main_expected_dur:.4f}",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10",
                str(seg2_main_mp4),
            ]
        )

        # Probe actual segment durations to compute exact xfade offsets with zero drift
        d0 = probe_duration_sec(seg0_title_mp4)
        d1 = probe_duration_sec(seg1_place_mp4)
        d2 = probe_duration_sec(seg2_main_mp4)

        xfade1_off = d0 - XFADE1_DUR
        xfade2_off = xfade1_off + d1 - XFADE2_DUR
        xfade3_off = xfade2_off + d2 - XFADE3_DUR
        end_dur = max(3.60, TOTAL_DURATION - xfade3_off)
        actual_total_dur = xfade3_off + end_dur

        run_cmd(
            [
                "ffmpeg", "-y",
                "-loop", "1", "-framerate", "60", "-t", f"{end_dur:.4f}", "-i", str(end_png),
                "-vf", "scale=1920:1080:flags=lanczos,fps=60,format=yuv420p",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10",
                str(seg3_end_mp4),
            ]
        )
        d3 = probe_duration_sec(seg3_end_mp4)
        actual_total_dur = xfade3_off + d3

        # Anchor audio hits precisely on observed source events mapped onto probed final output time
        place_out_sec = xfade1_off + (10.75 - CLIP1_SRC_START)
        bifrost_hit_out_sec = xfade2_off + clip2_expected + (28.85 - CLIP3_SRC_START)
        end_bell_out_sec = xfade3_off + 0.30

        synthesize_master_audio(raw_audio_wav, actual_total_dur, bifrost_hit_out_sec, place_out_sec, end_bell_out_sec)
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(raw_audio_wav),
                "-af",
                f"loudnorm=I=-14:TP=-1.0:LRA=11,afade=t=out:st={actual_total_dur - 0.8:.3f}:d=0.8",
                "-ar",
                str(SAMPLE_RATE),
                "-ac",
                "2",
                "-c:a",
                "pcm_s16le",
                str(norm_audio_wav),
            ]
        )

        # Stage C: Final stitch of the 4 uniform 1920x1080@60fps segments + frame-locked audio
        join_filter = ";".join(
            [
                "[0:v]settb=1/60,setpts=PTS-STARTPTS[v0]",
                "[1:v]settb=1/60,setpts=PTS-STARTPTS[v1]",
                "[2:v]settb=1/60,setpts=PTS-STARTPTS[v2]",
                "[3:v]settb=1/60,setpts=PTS-STARTPTS[v3]",
                f"[v0][v1]xfade=transition=fade:duration={XFADE1_DUR:.3f}:offset={xfade1_off:.4f}[xf1]",
                f"[xf1][v2]xfade=transition=fade:duration={XFADE2_DUR:.3f}:offset={xfade2_off:.4f}[xf2]",
                f"[xf2][v3]xfade=transition=fade:duration={XFADE3_DUR:.3f}:offset={xfade3_off:.4f},fade=t=in:st=0:d=0.45,fade=t=out:st={actual_total_dur - 0.75:.3f}:d=0.75,format=yuv420p[v_out]",
            ]
        )
        master_cmd = [
            "ffmpeg", "-y",
            "-i", str(seg0_title_mp4),
            "-i", str(seg1_place_mp4),
            "-i", str(seg2_main_mp4),
            "-i", str(seg3_end_mp4),
            "-i", str(norm_audio_wav),
            "-filter_complex", join_filter,
            "-map", "[v_out]",
            "-map", "4:a",
            "-c:v", "libx264",
            "-preset", "slow",
            "-crf", "17",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "256k",
            "-shortest",
            "-movflags", "+faststart",
            str(master_out),
        ]
        run_cmd(master_cmd)

        # Two-pass encode Discord shareable MP4 targeting <= 9.2 MB (< 10 MB Discord cap)
        passlog = tmp / "discord_2pass"
        target_total_bytes = 9_100_000
        audio_bps = 128_000
        video_bps = max(800_000, int((target_total_bytes * 8.0) / actual_total_dur - audio_bps))

        for _attempt in range(2):
            vbitrate_str = f"{video_bps // 1000}k"
            maxrate_str = f"{int(video_bps * 1.35) // 1000}k"
            bufsize_str = f"{int(video_bps * 2.0) // 1000}k"
            common_2p = [
                "ffmpeg", "-y",
                "-i", str(master_out),
                "-vf", "fps=30",
                "-c:v", "libx264",
                "-preset", "slow",
                "-b:v", vbitrate_str,
                "-maxrate", maxrate_str,
                "-bufsize", bufsize_str,
                "-pix_fmt", "yuv420p",
                "-passlogfile", str(passlog),
            ]
            run_cmd(common_2p + ["-pass", "1", "-an", "-f", "mp4", "/dev/null"])
            run_cmd(
                common_2p
                + [
                    "-pass", "2",
                    "-c:a", "aac",
                    "-b:a", "128k",
                    "-movflags", "+faststart",
                    str(discord_out),
                ]
            )
            size_bytes = discord_out.stat().st_size
            if size_bytes <= 9_800_000:
                break
            video_bps = int(video_bps * (9_000_000.0 / size_bytes))
        else:
            raise RuntimeError(f"Discord MP4 exceeded 10 MB limit after retry: {discord_out.stat().st_size} bytes")

        if qa_grid_out is not None:
            qa_grid_out.parent.mkdir(parents=True, exist_ok=True)
            run_cmd(
                [
                    "ffmpeg",
                    "-y",
                    "-v", "error",
                    "-i", str(master_out),
                    "-vf",
                    "fps=0.65,scale=480:270,drawbox=x=4:y=4:w=110:h=34:color=black@0.75:t=fill,"
                    "drawtext=text='%{pts\\:hms}':x=10:y=10:fontsize=22:fontcolor=yellow,tile=5x4",
                    "-frames:v", "1",
                    str(qa_grid_out),
                ]
            )

    master_mb = master_out.stat().st_size / (1024 * 1024)
    discord_mb = discord_out.stat().st_size / (1024 * 1024)
    print(f"[OK] Built Master 1080p60 MP4 : {master_out} ({master_mb:.2f} MB, dur={actual_total_dur:.2f}s)")
    print(f"[OK] Built Discord Share MP4  : {discord_out} ({discord_mb:.2f} MB, dur={actual_total_dur:.2f}s)")
    if qa_grid_out is not None:
        print(f"[OK] Rendered QA contact sheet: {qa_grid_out}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build FantisFactory Spire of Ascension preview trailer.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Source gameplay screencast (.webm/.mp4)")
    parser.add_argument("--output-master", type=Path, default=DEFAULT_MASTER_OUT, help="1080p60 master MP4 path")
    parser.add_argument("--output-discord", type=Path, default=DEFAULT_DISCORD_OUT, help="<10 MB Discord MP4 path")
    parser.add_argument("--qa-grid", type=Path, default=None, help="Optional QA contact sheet PNG path")
    return parser.parse_args(argv)


def main() -> int:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        print("ERROR: ffmpeg and ffprobe must be installed on PATH.", file=sys.stderr)
        return 1
    args = parse_args()
    build_preview_video(args.input, args.output_master, args.output_discord, args.qa_grid)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
