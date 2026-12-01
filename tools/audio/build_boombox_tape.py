#!/usr/bin/env python3
"""Master all 7 royalty-free medieval Boombox tracks and render cassette label art.

Outputs:
- assets/audio/boombox_mastered/SW_FF_Tape_Medieval_01..07.wav (48 kHz, 16-bit PCM, Stereo, -16 LUFS)
- assets/audio/boombox_mastered/tracklist_metadata.json
- assets/icons/T_FF_Tape_Medieval_Icon.png (512x512 RGBA)
- assets/textures/ui/T_FF_Tape_Medieval_Albedo.png (1024x1024 RGBA)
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
ICON_PATH = REPO_ROOT / "assets" / "icons" / "T_FF_Tape_Medieval_Icon.png"
ALBEDO_PATH = REPO_ROOT / "assets" / "textures" / "ui" / "T_FF_Tape_Medieval_Albedo.png"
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


TRACKS: tuple[BoomboxTrackSpec, ...] = (
    BoomboxTrackSpec(1, "01_The_Old_Tower_Inn.mp3", "SW_FF_Tape_Medieval_01", "The Old Tower Inn", "RandomMind", "CC0 1.0"),
    BoomboxTrackSpec(2, "02_Market_Day.mp3", "SW_FF_Tape_Medieval_02", "Market Day", "RandomMind", "CC0 1.0"),
    BoomboxTrackSpec(3, "03_The_Bards_Tale.mp3", "SW_FF_Tape_Medieval_03", "The Bard's Tale", "RandomMind", "CC0 1.0"),
    BoomboxTrackSpec(4, "04_Minstrel_Dance.mp3", "SW_FF_Tape_Medieval_04", "Minstrel Dance", "RandomMind", "CC0 1.0"),
    BoomboxTrackSpec(5, "05_Minstrel_Guild.mp3", "SW_FF_Tape_Medieval_05", "Minstrel Guild", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
    BoomboxTrackSpec(6, "06_The_Britons.mp3", "SW_FF_Tape_Medieval_06", "The Britons", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
    BoomboxTrackSpec(7, "07_Midnight_Tale.mp3", "SW_FF_Tape_Medieval_07", "Midnight Tale", "Kevin MacLeod (CC BY 4.0)", "CC BY 4.0"),
)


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

    # Gentle edge fades so start and end transitions sit cleanly in Boombox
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


def _parchment_canvas(w: int, h: int, seed: int = 42) -> Image.Image:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w * 0.5, h * 0.5
    rad = np.sqrt(((xx - cx) / (w * 0.68)) ** 2 + ((yy - cy) / (h * 0.68)) ** 2)
    vignette = np.clip(1.0 - 0.36 * (rad ** 1.8), 0.52, 1.0)
    grain = rng.normal(0.0, 5.5, size=(h, w))
    fibers = np.sin(xx * 0.045 + rng.normal(0.0, 0.6, (h, w))) * 2.5
    base_r = np.clip((232.0 * vignette + grain + fibers), 60, 248)
    base_g = np.clip((214.0 * vignette + grain * 0.9 + fibers * 0.8), 48, 236)
    base_b = np.clip((175.0 * vignette + grain * 0.8 + fibers * 0.5), 32, 205)
    rgb = np.stack([base_r, base_g, base_b], axis=-1).astype(np.uint8)
    alpha = np.full((h, w, 1), 255, dtype=np.uint8)
    return Image.fromarray(np.concatenate([rgb, alpha], axis=-1), mode="RGBA")


def _draw_lute_emblem(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, ink: tuple[int, int, int, int], gold: tuple[int, int, int, int]) -> None:
    # Stylized heraldic lute silhouette + sound hole + 4 strings
    bw = int(28 * scale)
    bh = int(36 * scale)
    draw.ellipse((cx - bw, cy - bh // 2, cx + bw, cy + bh), fill=gold, outline=ink, width=max(2, int(2.5 * scale)))
    # Sound hole
    hr = max(3, int(8 * scale))
    draw.ellipse((cx - hr, cy + int(4 * scale) - hr, cx + hr, cy + int(4 * scale) + hr), fill=ink)
    # Neck
    nw = max(3, int(5 * scale))
    neck_top = cy - int(58 * scale)
    draw.rectangle((cx - nw, neck_top, cx + nw, cy - bh // 3), fill=gold, outline=ink, width=max(1, int(2 * scale)))
    # Tilted pegbox
    draw.polygon(
        [
            (cx - nw, neck_top),
            (cx + nw, neck_top),
            (cx + int(16 * scale), neck_top - int(18 * scale)),
            (cx + int(5 * scale), neck_top - int(22 * scale)),
        ],
        fill=ink,
    )
    # Four lute strings
    for dx in (-2, -1, 1, 2):
        sx = cx + int(dx * 2.2 * scale)
        draw.line((sx, neck_top + 2, sx, cy + bh - int(6 * scale)), fill=(246, 234, 198, 230), width=max(1, int(1.2 * scale)))


def _draw_cassette_spool(draw: ImageDraw.ImageDraw, cx: int, cy: int, outer_r: int, inner_r: int) -> None:
    brass = (182, 138, 62, 255)
    brass_hi = (224, 184, 96, 255)
    oak = (54, 34, 20, 255)
    draw.ellipse((cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r), fill=oak, outline=brass, width=4)
    draw.ellipse((cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r), fill=(26, 18, 12, 255), outline=brass_hi, width=3)
    for k in range(6):
        ang = k * (math.pi / 3.0)
        x0 = cx + int(math.cos(ang) * (inner_r + 2))
        y0 = cy + int(math.sin(ang) * (inner_r + 2))
        x1 = cx + int(math.cos(ang) * (outer_r - 6))
        y1 = cy + int(math.sin(ang) * (outer_r - 6))
        draw.line((x0, y0, x1, y1), fill=brass, width=4)


def render_tape_artwork() -> None:
    ICON_PATH.parent.mkdir(parents=True, exist_ok=True)
    ALBEDO_PATH.parent.mkdir(parents=True, exist_ok=True)

    # --- 1. 512x512 Inventory / Boombox UI Icon ---
    icon = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    # Soft drop shadow
    shadow = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.rounded_rectangle((36, 98, 480, 418), radius=28, fill=(14, 10, 6, 195))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    icon = Image.alpha_composite(icon, shadow)

    # Dark carved walnut cassette shell
    shell = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(shell)
    d.rounded_rectangle((32, 92, 480, 408), radius=26, fill=(72, 46, 26, 255), outline=(196, 152, 68, 255), width=6)
    # Lower trapezoid magnetic head bridge
    d.polygon([(108, 408), (138, 344), (374, 344), (404, 408)], fill=(48, 30, 18, 255), outline=(186, 144, 64, 255), width=4)
    for hx in (164, 212, 300, 348):
        d.ellipse((hx - 8, 372, hx + 8, 388), fill=(22, 14, 8, 255), outline=(198, 158, 78, 255), width=2)

    # Inset aged parchment label panel
    label = _parchment_canvas(404, 210, seed=101)
    shell.paste(label, (54, 114), label)
    d = ImageDraw.Draw(shell)
    d.rounded_rectangle((54, 114, 458, 324), radius=10, outline=(136, 92, 34, 255), width=4)
    d.rectangle((64, 124, 448, 314), outline=(176, 46, 38, 210), width=2)

    # Central tape reel window + brass spools
    d.rounded_rectangle((112, 188, 400, 266), radius=16, fill=(36, 24, 16, 255), outline=(182, 140, 64, 255), width=4)
    _draw_cassette_spool(d, 168, 227, 29, 13)
    _draw_cassette_spool(d, 344, 227, 29, 13)
    # Visible parchment-brown magnetic ribbon connecting reels
    d.rectangle((196, 214, 316, 240), fill=(96, 62, 34, 255))

    # Heraldic lute crest & crimson wax seal between spools
    d.ellipse((226, 194, 286, 254), fill=(156, 30, 28, 255), outline=(222, 180, 92, 255), width=3)
    _draw_lute_emblem(d, 256, 232, 0.44, (44, 14, 10, 255), (235, 198, 116, 255))

    # Crisp legible medieval title banner & subtitle
    font_title = _load_serif_font(34, bold=True)
    font_sub = _load_serif_font(20, bold=False)
    title_txt = "BARD'S GUILD"
    sub_txt = "Songs of the Realm"
    tw = d.textlength(title_txt, font=font_title)
    d.text((256 - tw * 0.5, 133), title_txt, fill=(48, 24, 14, 255), font=font_title)
    sw = d.textlength(sub_txt, font=font_sub)
    d.text((256 - sw * 0.5, 276), sub_txt, fill=(138, 34, 26, 255), font=font_sub)

    # Corner brass rivets on cassette shell
    for rx, ry in ((48, 108), (464, 108), (48, 392), (464, 392)):
        d.ellipse((rx - 6, ry - 6, rx + 6, ry + 6), fill=(212, 170, 82, 255), outline=(88, 56, 24, 255), width=2)

    icon = Image.alpha_composite(icon, shell)
    icon.save(ICON_PATH, format="PNG")

    # --- 2. 1024x1024 Albedo Texture for UFGTapeData::mTapeTexture ---
    tex = _parchment_canvas(1024, 1024, seed=202)
    td = ImageDraw.Draw(tex)
    # Dark wood & brass rim framing for 3D tape shell UVs
    td.rectangle((0, 0, 1023, 1023), outline=(66, 42, 22, 255), width=36)
    td.rectangle((36, 36, 987, 987), outline=(192, 148, 66, 255), width=12)
    td.rectangle((62, 62, 961, 961), outline=(168, 40, 32, 220), width=5)

    # Subtle medieval five-line musical staff lines across background
    for band_y in (230, 740):
        for s in range(5):
            yy = band_y + s * 14
            td.line((96, yy, 928, yy), fill=(166, 138, 96, 95), width=2)

    # Illuminated drop-cap / lute medallion on left + tracklist calligraphy
    td.ellipse((110, 355, 340, 585), fill=(154, 32, 28, 255), outline=(216, 176, 88, 255), width=7)
    td.ellipse((124, 369, 326, 571), outline=(92, 18, 14, 255), width=3)
    _draw_lute_emblem(td, 225, 488, 1.55, (42, 16, 12, 255), (236, 198, 114, 255))

    font_h1 = _load_serif_font(62, bold=True)
    font_h2 = _load_serif_font(34, bold=False)
    font_list = _load_serif_font(27, bold=False)
    font_foot = _load_serif_font(18, bold=True)

    h1 = "BARD'S GUILD MIXTAPE"
    h2 = "Songs of the Realm · FantisFactory"
    td.text((512 - td.textlength(h1, font=font_h1) * 0.5, 108), h1, fill=(46, 22, 12, 255), font=font_h1)
    td.text((512 - td.textlength(h2, font=font_h2) * 0.5, 184), h2, fill=(144, 32, 26, 255), font=font_h2)

    # Ornamental divider
    td.line((130, 298, 894, 298), fill=(142, 98, 36, 255), width=4)
    for idx, t in enumerate(TRACKS):
        line_y = 332 + idx * 46
        entry = f"{t.index}. {t.title} — {t.artist.split(' (')[0]}"
        td.text((380, line_y), entry, fill=(42, 24, 14, 255), font=font_list)

    td.line((130, 710, 894, 710), fill=(142, 98, 36, 255), width=4)
    foot1 = "RandomMind (CC0 1.0) · Kevin MacLeod / incompetech.com (CC BY 4.0)"
    td.text((512 - td.textlength(foot1, font=font_foot) * 0.5, 845), foot1, fill=(76, 46, 24, 255), font=font_foot)

    tex.save(ALBEDO_PATH, format="PNG")


def verify_boombox(meta_path: Path) -> list[str]:
    errors: list[str] = []
    if not meta_path.exists():
        return [f"Missing metadata file: {meta_path}"]
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if len(meta.get("tracks", [])) != len(TRACKS):
        errors.append(f"Expected {len(TRACKS)} metadata tracks, got {len(meta.get('tracks', []))}")

    for spec in TRACKS:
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

    for img_path, expected_size in ((ICON_PATH, (512, 512)), (ALBEDO_PATH, (1024, 1024))):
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
    parser = argparse.ArgumentParser(description="Master medieval Boombox mixtape WAVs and tape artwork.")
    parser.add_argument("--verify", action="store_true", help="Verify mastered WAVs and PNG art.")
    parser.add_argument("--verify-only", action="store_true", help="Run verification without regenerating.")
    args = parser.parse_args()

    if not args.verify_only:
        BOOMBOX_OUT_DIR.mkdir(parents=True, exist_ok=True)
        entries = []
        for spec in TRACKS:
            arr, lufs = _master_track(spec)
            out_wav = BOOMBOX_OUT_DIR / f"{spec.asset_name}.wav"
            dur_s = _write_stereo_wav(out_wav, arr)
            pk_db = 20.0 * math.log10(float(np.max(np.abs(arr))) + 1e-12)
            print(
                f"[{spec.index}/7] {spec.asset_name:24s} {spec.title:20s} "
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
        METADATA_PATH.write_text(json.dumps({"tape_title": "Bard's Guild: Songs of the Realm", "tracks": entries}, indent=2) + "\n", encoding="utf-8")
        render_tape_artwork()
        print(f"Wrote {METADATA_PATH}, {ICON_PATH}, and {ALBEDO_PATH}")

    if args.verify or args.verify_only:
        errs = verify_boombox(METADATA_PATH)
        if errs:
            for e in errs:
                print(f"[FAIL] {e}", file=sys.stderr)
            return 1
        print("[OK] Verified 7 medieval Boombox WAVs (48kHz PCM16 stereo, <= -1 dBFS) and tape artwork.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
