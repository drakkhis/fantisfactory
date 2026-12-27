#!/usr/bin/env python3
"""Master all 4 royalty-free FantisFactory Boombox mixtapes (26 tracks) and render cassette label art.

Outputs:
- assets/audio/boombox_mastered/SW_FF_Tape_Medieval_01..07.wav
- assets/audio/boombox_mastered/SW_FF_Tape_HearthTavern_01..07.wav
- assets/audio/boombox_mastered/SW_FF_Tape_ClockworkBrass_01..06.wav
- assets/audio/boombox_mastered/SW_FF_Tape_ArcaneSanctum_01..06.wav
- assets/audio/boombox_mastered/tracklist_metadata.json
- assets/icons/T_FF_Tape_{Medieval,HearthTavern,ClockworkBrass,ArcaneSanctum}_Icon.png (512x512 RGBA)
- assets/textures/ui/T_FF_Tape_{Medieval,HearthTavern,ClockworkBrass,ArcaneSanctum}_Albedo.png (1024x1024 RGBA)
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


REPO_ROOT = Path(__file__).resolve().parents[2]
BOOMBOX_RAW_DIR = REPO_ROOT / "assets" / "audio" / "boombox_raw"
BOOMBOX_OUT_DIR = REPO_ROOT / "assets" / "audio" / "boombox_mastered"
ICONS_DIR = REPO_ROOT / "assets" / "icons"
UI_TEX_DIR = REPO_ROOT / "assets" / "textures" / "ui"
METADATA_PATH = BOOMBOX_OUT_DIR / "tracklist_metadata.json"

SR = 48000
CHANNELS = 2
TARGET_LUFS = -16.0
CEILING_DB = -1.0


@dataclasses.dataclass(frozen=True)
class BoomboxTrackSpec:
    index: int
    raw_file: str
    asset_name: str
    title: str
    artist: str
    license_name: str


@dataclasses.dataclass(frozen=True)
class BoomboxTapeSpec:
    tape_id: str
    title: str
    header: str
    subtitle: str
    footer: str
    icon_name: str
    albedo_name: str
    emblem: str  # "lute", "chalice", "gears", "star"
    shell_fill: tuple[int, int, int, int]
    shell_outline: tuple[int, int, int, int]
    bridge_fill: tuple[int, int, int, int]
    label_base: tuple[float, float, float]
    accent_col: tuple[int, int, int, int]
    ink_col: tuple[int, int, int, int]
    seal_fill: tuple[int, int, int, int]
    tracks: tuple[BoomboxTrackSpec, ...]


TAPES: tuple[BoomboxTapeSpec, ...] = (
    BoomboxTapeSpec(
        tape_id="Medieval",
        title="Bard's Guild: Songs of the Realm",
        header="BARD'S GUILD",
        subtitle="Songs of the Realm",
        footer="RandomMind (CC0 1.0) · Kevin MacLeod / incompetech.com (CC BY 4.0)",
        icon_name="T_FF_Tape_Medieval_Icon.png",
        albedo_name="T_FF_Tape_Medieval_Albedo.png",
        emblem="lute",
        shell_fill=(72, 46, 26, 255),
        shell_outline=(196, 152, 68, 255),
        bridge_fill=(48, 30, 18, 255),
        label_base=(232.0, 214.0, 175.0),
        accent_col=(156, 36, 28, 255),
        ink_col=(48, 24, 14, 255),
        seal_fill=(156, 30, 28, 255),
        tracks=(
            BoomboxTrackSpec(1, "01_The_Old_Tower_Inn.mp3", "SW_FF_Tape_Medieval_01", "The Old Tower Inn", "RandomMind", "CC0 1.0"),
            BoomboxTrackSpec(2, "02_Market_Day.mp3", "SW_FF_Tape_Medieval_02", "Market Day", "RandomMind", "CC0 1.0"),
            BoomboxTrackSpec(3, "03_The_Bards_Tale.mp3", "SW_FF_Tape_Medieval_03", "The Bard's Tale", "RandomMind", "CC0 1.0"),
            BoomboxTrackSpec(4, "04_Minstrel_Dance.mp3", "SW_FF_Tape_Medieval_04", "Minstrel Dance", "RandomMind", "CC0 1.0"),
            BoomboxTrackSpec(5, "05_Minstrel_Guild.mp3", "SW_FF_Tape_Medieval_05", "Minstrel Guild", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(6, "06_The_Britons.mp3", "SW_FF_Tape_Medieval_06", "The Britons", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(7, "07_Midnight_Tale.mp3", "SW_FF_Tape_Medieval_07", "Midnight Tale", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
        ),
    ),
    BoomboxTapeSpec(
        tape_id="HearthTavern",
        title="Bard's Guild: Hearth & Tavern Ballads",
        header="HEARTH & TAVERN",
        subtitle="Folk & Feasting Ballads",
        footer="Kevin MacLeod / incompetech.com (CC BY 4.0) · RandomMind (CC0 1.0)",
        icon_name="T_FF_Tape_HearthTavern_Icon.png",
        albedo_name="T_FF_Tape_HearthTavern_Albedo.png",
        emblem="chalice",
        shell_fill=(32, 62, 42, 255),
        shell_outline=(212, 168, 72, 255),
        bridge_fill=(22, 42, 28, 255),
        label_base=(234.0, 222.0, 186.0),
        accent_col=(24, 112, 62, 255),
        ink_col=(26, 46, 28, 255),
        seal_fill=(24, 116, 62, 255),
        tracks=(
            BoomboxTrackSpec(1, "t2_01_Master_of_the_Feast.mp3", "SW_FF_Tape_HearthTavern_01", "Master of the Feast", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(2, "t2_02_Village_Consort.mp3", "SW_FF_Tape_HearthTavern_02", "Village Consort", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(3, "t2_03_Folk_Round.mp3", "SW_FF_Tape_HearthTavern_03", "Folk Round", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(4, "t2_04_Kings_Feast.mp3", "SW_FF_Tape_HearthTavern_04", "King's Feast", "RandomMind", "CC0 1.0"),
            BoomboxTrackSpec(5, "t2_05_Harvest_Season.mp3", "SW_FF_Tape_HearthTavern_05", "Harvest Season", "RandomMind", "CC0 1.0"),
            BoomboxTrackSpec(6, "t2_06_Pippin_the_Hunchback.mp3", "SW_FF_Tape_HearthTavern_06", "Pippin the Hunchback", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(7, "t2_07_Celtic_Impulse.mp3", "SW_FF_Tape_HearthTavern_07", "Celtic Impulse", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
        ),
    ),
    BoomboxTapeSpec(
        tape_id="ClockworkBrass",
        title="Artificer's Guild: Clockwork & Brassworks",
        header="CLOCKWORK",
        subtitle="Brassworks & Steam",
        footer="Kevin MacLeod · Scott Buckley / scottbuckley.com.au (CC BY 4.0)",
        icon_name="T_FF_Tape_ClockworkBrass_Icon.png",
        albedo_name="T_FF_Tape_ClockworkBrass_Albedo.png",
        emblem="gears",
        shell_fill=(44, 48, 56, 255),
        shell_outline=(216, 148, 56, 255),
        bridge_fill=(30, 32, 38, 255),
        label_base=(226.0, 186.0, 120.0),
        accent_col=(168, 74, 24, 255),
        ink_col=(36, 24, 16, 255),
        seal_fill=(178, 78, 26, 255),
        tracks=(
            BoomboxTrackSpec(1, "t3_01_Industrial_Revolution.mp3", "SW_FF_Tape_ClockworkBrass_01", "Industrial Revolution", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(2, "t3_02_Gaslamp_Funworks.mp3", "SW_FF_Tape_ClockworkBrass_02", "Gaslamp Funworks", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(3, "t3_03_Professor_Umlaut.mp3", "SW_FF_Tape_ClockworkBrass_03", "Professor Umlaut", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(4, "t3_04_Theory_of_Machines.mp3", "SW_FF_Tape_ClockworkBrass_04", "Theory of Machines", "Scott Buckley (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(5, "t3_05_Juggernaut.mp3", "SW_FF_Tape_ClockworkBrass_05", "Juggernaut", "Scott Buckley (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(6, "t3_06_Three_Sheets_to_the_Wind.mp3", "SW_FF_Tape_ClockworkBrass_06", "Three Sheets to the Wind", "Scott Buckley (CC BY 4.0)", "CC BY 4.0"),
        ),
    ),
    BoomboxTapeSpec(
        tape_id="ArcaneSanctum",
        title="Collegium Arcana: Sanctum & Starfire",
        header="ARCANE SANCTUM",
        subtitle="Starfire & Alchemy",
        footer="Kevin MacLeod / incompetech.com (CC BY 4.0) · RandomMind (CC0 1.0)",
        icon_name="T_FF_Tape_ArcaneSanctum_Icon.png",
        albedo_name="T_FF_Tape_ArcaneSanctum_Albedo.png",
        emblem="star",
        shell_fill=(44, 24, 72, 255),
        shell_outline=(116, 212, 244, 255),
        bridge_fill=(28, 16, 48, 255),
        label_base=(214.0, 204.0, 240.0),
        accent_col=(82, 34, 152, 255),
        ink_col=(28, 18, 54, 255),
        seal_fill=(86, 36, 158, 255),
        tracks=(
            BoomboxTrackSpec(1, "t4_01_Angevin.mp3", "SW_FF_Tape_ArcaneSanctum_01", "Angevin", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(2, "t4_02_Lord_of_the_Land.mp3", "SW_FF_Tape_ArcaneSanctum_02", "Lord of the Land", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(3, "t4_03_Magic_Forest.mp3", "SW_FF_Tape_ArcaneSanctum_03", "Magic Forest", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(4, "t4_04_Enchanted_Valley.mp3", "SW_FF_Tape_ArcaneSanctum_04", "Enchanted Valley", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(5, "t4_05_Teller_of_the_Tales.mp3", "SW_FF_Tape_ArcaneSanctum_05", "Teller of the Tales", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
            BoomboxTrackSpec(6, "t4_06_Rising_Moon.mp3", "SW_FF_Tape_ArcaneSanctum_06", "Rising Moon", "RandomMind", "CC0 1.0"),
        ),
    ),
)

# Back-compat export for any script expecting TRACKS
TRACKS: tuple[BoomboxTrackSpec, ...] = TAPES[0].tracks


def _decode_stereo(path: Path) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(path),
        "-af", f"aresample={SR}", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-",
    ]
    raw = subprocess.check_output(cmd)
    arr = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    if arr.size < SR * 5:
        raise RuntimeError(f"Decoded Boombox track unexpectedly short: {path}")
    arr = arr.reshape((-1, 2))
    arr -= np.mean(arr, axis=0, keepdims=True)
    return arr


def _trim_silence(arr: np.ndarray, thresh_db: float = -55.0) -> np.ndarray:
    thresh = 10.0 ** (thresh_db / 20.0)
    env = np.max(np.abs(arr), axis=1)
    idx = np.nonzero(env >= thresh)[0]
    if idx.size == 0:
        return arr
    lead = max(0, int(idx[0]) - int(0.08 * SR))
    tail = min(arr.shape[0], int(idx[-1]) + int(0.28 * SR))
    return arr[lead:tail].copy()


def _soft_limit_stereo(arr: np.ndarray, ceiling_db: float = CEILING_DB) -> np.ndarray:
    ceil = 10.0 ** (ceiling_db / 20.0)
    knee = ceil * 0.78
    out = arr.copy()
    abs_x = np.abs(out)
    over = abs_x > knee
    if np.any(over):
        excess = (abs_x[over] - knee) / max(1e-6, ceil - knee)
        out[over] = np.sign(out[over]) * (knee + (ceil - knee) * np.tanh(excess))
    pk = float(np.max(np.abs(out)))
    if pk > ceil:
        out *= (ceil * 0.995) / pk
    return out


def _measure_ebur128_stereo(arr: np.ndarray) -> float:
    f32 = arr.astype(np.float32).tobytes()
    proc = subprocess.run(
        ["ffmpeg", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0", "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        input=f32,
        capture_output=True,
        check=True,
    )
    stderr = proc.stderr.decode("utf-8", errors="replace")
    matches = re.findall(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", stderr)
    if not matches:
        raise RuntimeError(f"Could not read ebur128 integrated LUFS from ffmpeg output:\n{stderr[-400:]}")
    return float(matches[-1])


def _master_track(spec: BoomboxTrackSpec) -> tuple[np.ndarray, float]:
    src = BOOMBOX_RAW_DIR / spec.raw_file
    if not src.exists():
        raise FileNotFoundError(f"Missing Boombox raw track: {src}")

    arr = _trim_silence(_decode_stereo(src))
    for _pass in range(2):
        lufs = _measure_ebur128_stereo(arr)
        gain_db = TARGET_LUFS - lufs
        if abs(gain_db) < 0.25:
            break
        arr = _soft_limit_stereo(arr * (10.0 ** (gain_db / 20.0)), ceiling_db=CEILING_DB)
    arr = _soft_limit_stereo(arr, ceiling_db=CEILING_DB)

    fi = int(0.05 * SR)
    fo = int(0.30 * SR)
    if arr.shape[0] > fi + fo:
        t_in = np.sin(0.5 * math.pi * np.linspace(0.0, 1.0, fi))[:, None]
        t_out = np.sin(0.5 * math.pi * np.linspace(1.0, 0.0, fo))[:, None]
        arr[:fi] *= t_in
        arr[-fo:] *= t_out

    final_lufs = _measure_ebur128_stereo(arr)
    return arr, final_lufs


def _write_stereo_wav(out_path: Path, arr: np.ndarray) -> float:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.round(np.clip(arr, -0.98, 0.98) * 32767.0).astype("<i2")
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return arr.shape[0] / float(SR)


def _load_serif_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/gsfonts/NimbusRoman-Bold.otf",
            "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/TTF/DejaVuSerif.ttf",
            "/usr/share/fonts/noto/NotoSerif-MediumItalic.ttf",
            "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _tinted_canvas(w: int, h: int, base_rgb: tuple[float, float, float], seed: int = 42) -> Image.Image:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.5, h * 0.5
    rad = np.sqrt(((xx - cx) / (w * 0.68)) ** 2 + ((yy - cy) / (h * 0.68)) ** 2)
    vignette = np.clip(1.0 - 0.36 * (rad ** 1.8), 0.52, 1.0)
    grain = rng.normal(0.0, 5.0, size=(h, w))
    fibers = np.sin(xx * 0.045 + rng.normal(0.0, 0.6, (h, w))) * 2.5
    r0, g0, b0 = base_rgb
    base_r = np.clip((r0 * vignette + grain + fibers), 36, 250)
    base_g = np.clip((g0 * vignette + grain * 0.9 + fibers * 0.8), 32, 245)
    base_b = np.clip((b0 * vignette + grain * 0.8 + fibers * 0.5), 28, 248)
    rgb = np.stack([base_r, base_g, base_b], axis=-1).astype(np.uint8)
    alpha = np.full((h, w, 1), 255, dtype=np.uint8)
    return Image.fromarray(np.concatenate([rgb, alpha], axis=-1), mode="RGBA")


def _draw_emblem(draw: ImageDraw.ImageDraw, kind: str, cx: int, cy: int, scale: float, ink: tuple[int, int, int, int], gold: tuple[int, int, int, int]) -> None:
    if kind == "lute":
        bw, bh = int(28 * scale), int(36 * scale)
        draw.ellipse((cx - bw, cy - bh // 2, cx + bw, cy + bh), fill=gold, outline=ink, width=max(2, int(2.5 * scale)))
        hr = max(3, int(8 * scale))
        draw.ellipse((cx - hr, cy + int(4 * scale) - hr, cx + hr, cy + int(4 * scale) + hr), fill=ink)
        nw = max(3, int(5 * scale))
        neck_top = cy - int(58 * scale)
        draw.rectangle((cx - nw, neck_top, cx + nw, cy - bh // 3), fill=gold, outline=ink, width=max(1, int(2 * scale)))
        draw.polygon(
            [(cx - nw, neck_top), (cx + nw, neck_top), (cx + int(16 * scale), neck_top - int(18 * scale)), (cx + int(5 * scale), neck_top - int(22 * scale))],
            fill=ink,
        )
        for dx in (-2, -1, 1, 2):
            sx = cx + int(dx * 2.2 * scale)
            draw.line((sx, neck_top + 2, sx, cy + bh - int(6 * scale)), fill=(246, 234, 198, 230), width=max(1, int(1.2 * scale)))
    elif kind == "chalice":
        # Heraldic tavern goblet / harp-chalice silhouette
        r_cup = int(26 * scale)
        draw.pieslice((cx - r_cup, cy - int(46 * scale), cx + r_cup, cy + int(6 * scale)), 0, 180, fill=gold, outline=ink, width=max(2, int(2.5 * scale)))
        draw.rectangle((cx - r_cup, cy - int(24 * scale), cx + r_cup, cy - int(18 * scale)), fill=gold, outline=ink, width=max(1, int(2 * scale)))
        draw.rectangle((cx - int(5 * scale), cy + int(2 * scale), cx + int(5 * scale), cy + int(28 * scale)), fill=gold, outline=ink, width=max(1, int(2 * scale)))
        draw.polygon([(cx - int(22 * scale), cy + int(34 * scale)), (cx + int(22 * scale), cy + int(34 * scale)), (cx + int(12 * scale), cy + int(24 * scale)), (cx - int(12 * scale), cy + int(24 * scale))], fill=gold, outline=ink)
    elif kind == "gears":
        # Crisp steampunk 8-tooth brass gear
        outer_r = int(34 * scale)
        inner_r = int(24 * scale)
        hole_r = int(10 * scale)
        pts = []
        for k in range(16):
            ang = k * (math.pi / 8.0)
            rad = outer_r if (k % 2 == 0) else inner_r
            pts.append((cx + math.cos(ang) * rad, cy - int(6 * scale) + math.sin(ang) * rad))
        draw.polygon(pts, fill=gold, outline=ink)
        draw.ellipse((cx - hole_r, cy - int(6 * scale) - hole_r, cx + hole_r, cy - int(6 * scale) + hole_r), fill=ink, outline=gold, width=max(1, int(2 * scale)))
    else:  # "star"
        # Glowing 8-point celestial star
        outer_r = int(38 * scale)
        inner_r = int(14 * scale)
        pts = []
        for k in range(16):
            ang = k * (math.pi / 8.0) - math.pi / 2.0
            rad = outer_r if (k % 2 == 0) else inner_r
            pts.append((cx + math.cos(ang) * rad, cy - int(6 * scale) + math.sin(ang) * rad))
        draw.polygon(pts, fill=(136, 234, 255, 255), outline=gold)
        cr = int(9 * scale)
        draw.ellipse((cx - cr, cy - int(6 * scale) - cr, cx + cr, cy - int(6 * scale) + cr), fill=gold, outline=ink, width=max(1, int(2 * scale)))


def _draw_cassette_spool(draw: ImageDraw.ImageDraw, cx: int, cy: int, outer_r: int, inner_r: int, rim_col: tuple[int, int, int, int]) -> None:
    brass_hi = (min(255, rim_col[0] + 35), min(255, rim_col[1] + 35), min(255, rim_col[2] + 25), 255)
    oak = (42, 30, 24, 255)
    draw.ellipse((cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r), fill=oak, outline=rim_col, width=4)
    draw.ellipse((cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r), fill=(22, 16, 14, 255), outline=brass_hi, width=3)
    for k in range(6):
        ang = k * (math.pi / 3.0)
        x0 = cx + int(math.cos(ang) * (inner_r + 2))
        y0 = cy + int(math.sin(ang) * (inner_r + 2))
        x1 = cx + int(math.cos(ang) * (outer_r - 6))
        y1 = cy + int(math.sin(ang) * (outer_r - 6))
        draw.line((x0, y0, x1, y1), fill=rim_col, width=4)


def render_tape_artwork(tape: BoomboxTapeSpec, seed_idx: int) -> None:
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    UI_TEX_DIR.mkdir(parents=True, exist_ok=True)
    icon_path = ICONS_DIR / tape.icon_name
    albedo_path = UI_TEX_DIR / tape.albedo_name

    # --- 1. 512x512 Inventory / Boombox UI Icon ---
    icon = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.rounded_rectangle((36, 98, 480, 418), radius=28, fill=(10, 8, 6, 200))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    icon = Image.alpha_composite(icon, shadow)

    shell = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(shell)
    d.rounded_rectangle((32, 92, 480, 408), radius=26, fill=tape.shell_fill, outline=tape.shell_outline, width=6)
    d.polygon([(108, 408), (138, 344), (374, 344), (404, 408)], fill=tape.bridge_fill, outline=tape.shell_outline, width=4)
    for hx in (164, 212, 300, 348):
        d.ellipse((hx - 8, 372, hx + 8, 388), fill=(18, 14, 12, 255), outline=tape.shell_outline, width=2)

    label = _tinted_canvas(404, 210, tape.label_base, seed=101 + seed_idx * 17)
    shell.paste(label, (54, 114), label)
    d = ImageDraw.Draw(shell)
    d.rounded_rectangle((54, 114, 458, 324), radius=10, outline=tape.shell_outline, width=4)
    d.rectangle((64, 124, 448, 314), outline=tape.accent_col, width=2)

    d.rounded_rectangle((112, 188, 400, 266), radius=16, fill=(28, 22, 18, 255), outline=tape.shell_outline, width=4)
    _draw_cassette_spool(d, 168, 227, 29, 13, tape.shell_outline)
    _draw_cassette_spool(d, 344, 227, 29, 13, tape.shell_outline)
    d.rectangle((196, 214, 316, 240), fill=(88, 60, 38, 255))

    d.ellipse((226, 194, 286, 254), fill=tape.seal_fill, outline=(232, 194, 102, 255), width=3)
    _draw_emblem(d, tape.emblem, 256, 232, 0.44, (32, 16, 12, 255), (240, 204, 116, 255))

    font_title = _load_serif_font(31 if len(tape.header) > 12 else 34, bold=True)
    font_sub = _load_serif_font(20, bold=False)
    tw = d.textlength(tape.header, font=font_title)
    d.text((256 - tw * 0.5, 134), tape.header, fill=tape.ink_col, font=font_title)
    sw = d.textlength(tape.subtitle, font=font_sub)
    d.text((256 - sw * 0.5, 276), tape.subtitle, fill=tape.accent_col, font=font_sub)

    for rx, ry in ((48, 108), (464, 108), (48, 392), (464, 392)):
        d.ellipse((rx - 6, ry - 6, rx + 6, ry + 6), fill=tape.shell_outline, outline=(48, 34, 20, 255), width=2)

    icon = Image.alpha_composite(icon, shell)
    icon.save(icon_path, format="PNG")

    # --- 2. 1024x1024 Albedo Texture for UFGTapeData::mTapeTexture ---
    tex = _tinted_canvas(1024, 1024, tape.label_base, seed=202 + seed_idx * 31)
    td = ImageDraw.Draw(tex)
    td.rectangle((0, 0, 1023, 1023), outline=tape.shell_fill, width=36)
    td.rectangle((36, 36, 987, 987), outline=tape.shell_outline, width=12)
    td.rectangle((62, 62, 961, 961), outline=tape.accent_col, width=5)

    for band_y in (230, 740):
        for s in range(5):
            yy = band_y + s * 14
            td.line((96, yy, 928, yy), fill=(tape.ink_col[0], tape.ink_col[1], tape.ink_col[2], 70), width=2)

    td.ellipse((110, 355, 340, 585), fill=tape.seal_fill, outline=(224, 184, 96, 255), width=7)
    td.ellipse((124, 369, 326, 571), outline=tape.ink_col, width=3)
    _draw_emblem(td, tape.emblem, 225, 488, 1.55, (32, 16, 12, 255), (242, 206, 118, 255))

    font_h1 = _load_serif_font(54, bold=True)
    font_h2 = _load_serif_font(34, bold=False)
    font_list = _load_serif_font(26, bold=False)
    font_foot = _load_serif_font(18, bold=True)

    h1 = f"{tape.header} MIXTAPE"
    h2 = f"{tape.subtitle} · FantisFactory"
    td.text((512 - td.textlength(h1, font=font_h1) * 0.5, 108), h1, fill=tape.ink_col, font=font_h1)
    td.text((512 - td.textlength(h2, font=font_h2) * 0.5, 184), h2, fill=tape.accent_col, font=font_h2)

    td.line((130, 298, 894, 298), fill=tape.shell_outline, width=4)
    for idx, t in enumerate(tape.tracks):
        line_y = 332 + idx * 50
        entry = f"{t.index}. {t.title} — {t.artist.split(' (')[0]}"
        td.text((380, line_y), entry, fill=tape.ink_col, font=font_list)

    td.line((130, 710, 894, 710), fill=tape.shell_outline, width=4)
    td.text((512 - td.textlength(tape.footer, font=font_foot) * 0.5, 845), tape.footer, fill=tape.ink_col, font=font_foot)

    tex.save(albedo_path, format="PNG")


def verify_boombox(meta_path: Path) -> list[str]:
    errors: list[str] = []
    if not meta_path.exists():
        return [f"Missing metadata file: {meta_path}"]
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    tapes_meta = meta.get("tapes", {})

    for tape in TAPES:
        t_entries = tapes_meta.get(tape.tape_id, {}).get("tracks", [])
        if len(t_entries) != len(tape.tracks):
            errors.append(f"Tape {tape.tape_id}: expected {len(tape.tracks)} metadata tracks, got {len(t_entries)}")

        for spec in tape.tracks:
            wav_path = BOOMBOX_OUT_DIR / f"{spec.asset_name}.wav"
            if not wav_path.exists():
                errors.append(f"Missing Boombox WAV: {wav_path}")
                continue
            with wave.open(str(wav_path), "rb") as wf:
                ch = wf.getnchannels()
                sw = wf.getsampwidth()
                sr = wf.getframerate()
                nframes = wf.getnframes()
                raw = wf.readframes(nframes)
            if sr != SR or ch != 2 or sw != 2:
                errors.append(f"{spec.asset_name}: expected 48kHz/2ch/16bit, got {sr}Hz/{ch}ch/{sw*8}bit")
            arr = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
            pk_db = 20.0 * math.log10(float(np.max(np.abs(arr))) + 1e-12)
            if pk_db > -0.95:
                errors.append(f"{spec.asset_name}: peak {pk_db:.2f} dBFS > -0.95 dBFS")

        for img_path, expected_size in ((ICONS_DIR / tape.icon_name, (512, 512)), (UI_TEX_DIR / tape.albedo_name, (1024, 1024))):
            if not img_path.exists():
                errors.append(f"Missing Boombox artwork: {img_path}")
                continue
            with Image.open(img_path) as im:
                if im.size != expected_size or im.mode != "RGBA":
                    errors.append(f"{img_path.name}: expected {expected_size} RGBA, got {im.size} {im.mode}")
                px = np.asarray(im, dtype=np.float64)
                if float(np.std(px[..., :3])) < 12.0:
                    errors.append(f"{img_path.name}: suspiciously flat RGB std")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Master all 4 FantisFactory Boombox mixtapes and tape artwork.")
    parser.add_argument("--verify", action="store_true", help="Verify mastered WAVs and PNG art.")
    parser.add_argument("--verify-only", action="store_true", help="Run verification without regenerating.")
    parser.add_argument("--skip-existing", action="store_true", help="Skip mastering WAVs that already exist.")
    args = parser.parse_args()

    if not args.verify_only:
        BOOMBOX_OUT_DIR.mkdir(parents=True, exist_ok=True)
        existing_meta = json.loads(METADATA_PATH.read_text(encoding="utf-8")) if METADATA_PATH.exists() else {}
        existing_by_asset = {}
        for t in existing_meta.get("tracks", []):
            existing_by_asset[t["asset_name"]] = t
        for tdata in existing_meta.get("tapes", {}).values():
            for t in tdata.get("tracks", []):
                existing_by_asset[t["asset_name"]] = t

        tapes_out: dict[str, dict] = {}
        for t_idx, tape in enumerate(TAPES):
            entries = []
            for spec in tape.tracks:
                out_wav = BOOMBOX_OUT_DIR / f"{spec.asset_name}.wav"
                if args.skip_existing and out_wav.exists() and spec.asset_name in existing_by_asset:
                    e = existing_by_asset[spec.asset_name]
                    entries.append(e)
                    print(f"[{tape.tape_id} {spec.index}/{len(tape.tracks)}] SKIP {spec.asset_name} (dur={e['duration_sec']:.2f}s)")
                    continue
                arr, lufs = _master_track(spec)
                dur_s = _write_stereo_wav(out_wav, arr)
                pk_db = 20.0 * math.log10(float(np.max(np.abs(arr))) + 1e-12)
                print(
                    f"[{tape.tape_id} {spec.index}/{len(tape.tracks)}] {spec.asset_name:32s} {spec.title:24s} "
                    f"dur={dur_s:6.2f}s  LUFS={lufs:6.2f}  peak={pk_db:6.2f}dBFS"
                )
                entries.append(
                    {
                        "index": spec.index,
                        "asset_name": spec.asset_name,
                        "title": spec.title,
                        "artist": spec.artist,
                        "license": spec.license_name,
                        "duration_sec": round(dur_s, 3),
                        "lufs": round(lufs, 2),
                        "sample_rate": SR,
                        "channels": CHANNELS,
                    }
                )
            tapes_out[tape.tape_id] = {"tape_title": tape.title, "tracks": entries}
            render_tape_artwork(tape, t_idx)

        payload = {
            "tape_title": TAPES[0].title,
            "tracks": tapes_out["Medieval"]["tracks"],
            "tapes": tapes_out,
        }
        METADATA_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {METADATA_PATH} and rendered all 4 cassette icon + albedo sets.")

    if args.verify or args.verify_only:
        errs = verify_boombox(METADATA_PATH)
        if errs:
            for e in errs:
                print(f"[FAIL] {e}", file=sys.stderr)
            return 1
        total_tracks = sum(len(t.tracks) for t in TAPES)
        print(f"[OK] Verified all {len(TAPES)} Boombox mixtapes ({total_tracks} WAVs, 48kHz PCM16 stereo, <= -1 dBFS) and cassette artwork.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
