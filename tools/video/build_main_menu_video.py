#!/usr/bin/env python3
"""Build a seamless looped JPEG frame sequence for FantisFactory's Main Menu video backdrop.

Supports two modes:
  1. Real footage (--input <raw.mkv|mp4>): extracts [start .. start + duration + crossfade],
     performs a raised-cosine overlap dissolve so frame (N-1) -> frame 0 is pixel-continuous,
     applies an optional left-side menu legibility scrim, and writes 1920x1080@24fps JPEGs + meta.json
     to FantisFactoryMedia/Movies/MainMenuFrames/.
  2. Test loop (--generate-test-loop): synthesizes a seamless 12s animated FantisFactory twilight
     ember/orrery test loop at 1920x1080@24fps so the C++ player & packaging pipeline can be verified
     end-to-end before swapping in an OBS recording from FantisFactory_MainMenu.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_OUT_DIR = REPO_ROOT / "FantisFactoryMedia" / "Movies" / "MainMenuFrames"
DEFAULT_PREVIEW_MP4 = REPO_ROOT / "assets" / "video" / "QA_Fantis_MainMenu_Loop.mp4"
DEFAULT_CONTACT_PNG = REPO_ROOT / "assets" / "video" / "QA_Fantis_MainMenu_Contact.png"


def make_scrim_and_vignette_mask(width: int, height: int, left_scrim: float, vignette: float) -> np.ndarray:
    """Returns a (H, W, 1) float32 multiplier mask in [0, 1] for subtle left-edge menu legibility."""
    xs = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]

    mask = np.ones((height, width), dtype=np.float32)

    if left_scrim > 0.0:
        # Smooth cubic fade across the left 38% of the screen where Main Menu buttons live.
        t = np.clip(xs / 0.38, 0.0, 1.0)
        smooth = 1.0 - (3.0 * t * t - 2.0 * t * t * t)
        mask *= 1.0 - float(left_scrim) * smooth

    if vignette > 0.0:
        dx = (xs - 0.5) * 2.0
        dy = (ys - 0.5) * 2.0
        r2 = np.clip(dx * dx + dy * dy, 0.0, 2.0)
        v = np.clip((r2 - 0.45) / 1.55, 0.0, 1.0)
        mask *= 1.0 - float(vignette) * (v * v)

    return mask[:, :, None]


def apply_mask_rgb(arr: np.ndarray, mask: np.ndarray) -> np.ndarray:
    out = np.clip(arr.astype(np.float32) * mask, 0.0, 255.0)
    return out.astype(np.uint8)


def build_contact_sheet(frames_dir: Path, frame_count: int, out_png: Path) -> None:
    """Save a 3x2 QA contact sheet covering start, crossfade mid, quartiles, and loop seam."""
    indices = [
        0,
        min(frame_count - 1, max(1, frame_count // 12)),
        min(frame_count - 1, frame_count // 4),
        min(frame_count - 1, frame_count // 2),
        min(frame_count - 1, (frame_count * 3) // 4),
        frame_count - 1,
    ]
    labels = [
        f"frame_{indices[0]:04d} (Loop Start)",
        f"frame_{indices[1]:04d} (Crossfade Mid)",
        f"frame_{indices[2]:04d} (25%)",
        f"frame_{indices[3]:04d} (50%)",
        f"frame_{indices[4]:04d} (75%)",
        f"frame_{indices[5]:04d} (Loop End -> Seam)",
    ]
    tw, th = 640, 360
    sheet = Image.new("RGB", (tw * 3, th * 2), (18, 16, 20))
    draw = ImageDraw.Draw(sheet)
    for slot, (idx, label) in enumerate(zip(indices, labels)):
        fp = frames_dir / f"frame_{idx:04d}.jpg"
        with Image.open(fp) as im:
            thumb = im.resize((tw, th), Image.Resampling.LANCZOS)
        ox = (slot % 3) * tw
        oy = (slot // 3) * th
        sheet.paste(thumb, (ox, oy))
        draw.rectangle([ox + 8, oy + 8, ox + 310, oy + 34], fill=(12, 10, 14))
        draw.text((ox + 14, oy + 14), label, fill=(245, 224, 170))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png, optimize=True)


def encode_preview_mp4(frames_dir: Path, fps: float, out_mp4: Path, loops: int = 2) -> None:
    if not shutil.which("ffmpeg"):
        return
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-stream_loop",
        str(max(0, loops - 1)),
        "-framerate",
        f"{fps:.6f}",
        "-i",
        str(frames_dir / "frame_%04d.jpg"),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "20",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)


def process_input_video(args: argparse.Namespace) -> int:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found in PATH")
    in_path = Path(args.input).expanduser().resolve()
    if not in_path.is_file():
        raise FileNotFoundError(f"Input video not found: {in_path}")

    fps = float(args.fps)
    width = int(args.width)
    height = int(args.height)
    n_frames = max(24, int(round(args.duration * fps)))
    k_fade = max(0, min(n_frames // 2, int(round(args.crossfade * fps))))
    total_extract = n_frames + k_fade
    extract_sec = (total_extract + 2) / fps

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("frame_*.jpg"):
        old.unlink()

    mask = make_scrim_and_vignette_mask(width, height, args.left_scrim, args.vignette)

    with tempfile.TemporaryDirectory(prefix="ff_mainmenu_raw_") as tmp:
        tmp_dir = Path(tmp)
        vf = (
            f"fps={fps:.6f},"
            f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={width}:{height}"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-ss",
            f"{args.start:.3f}",
            "-i",
            str(in_path),
            "-t",
            f"{extract_sec:.3f}",
            "-vf",
            vf,
            "-frames:v",
            str(total_extract),
            "-compression_level",
            "1",
            str(tmp_dir / "raw_%05d.png"),
        ]
        subprocess.run(cmd, check=True)

        raw_files = sorted(tmp_dir.glob("raw_*.png"))
        if len(raw_files) < n_frames:
            raise RuntimeError(
                f"Input clip yielded only {len(raw_files)} frames at {fps} fps; "
                f"need at least {n_frames} (record >= {args.start + args.duration + args.crossfade:.1f}s)."
            )
        # Clamp crossfade if the source clip was slightly shorter than duration + crossfade.
        k_fade = min(k_fade, len(raw_files) - n_frames)

        total_bytes = 0
        for i in range(n_frames):
            with Image.open(raw_files[i]) as im_a:
                arr_a = np.asarray(im_a.convert("RGB"), dtype=np.float32)
            if i < k_fade:
                with Image.open(raw_files[n_frames + i]) as im_b:
                    arr_b = np.asarray(im_b.convert("RGB"), dtype=np.float32)
                # Raised-cosine dissolve from tail (frame N+i) -> head (frame i):
                # frame 0 ~= raw[N] (continuous after frame N-1 = raw[N-1]),
                # frame K-1 ~= raw[K-1] (continuous before frame K = raw[K]).
                w = 0.5 - 0.5 * math.cos(math.pi * (i + 0.5) / float(k_fade))
                blended = arr_b * (1.0 - w) + arr_a * w
                final_arr = apply_mask_rgb(blended, mask)
            else:
                final_arr = apply_mask_rgb(arr_a, mask)

            out_fp = out_dir / f"frame_{i:04d}.jpg"
            Image.fromarray(final_arr, mode="RGB").save(
                out_fp,
                format="JPEG",
                quality=int(args.quality),
                optimize=True,
                subsampling=int(args.subsampling),
            )
            total_bytes += out_fp.stat().st_size

    meta = {
        "version": 1,
        "fps": fps,
        "width": width,
        "height": height,
        "frameCount": n_frames,
        "crossfadeFrames": k_fade,
        "source": in_path.name,
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    if not args.no_qa:
        build_contact_sheet(out_dir, n_frames, Path(args.contact_png))
        encode_preview_mp4(out_dir, fps, Path(args.preview_mp4))

    print(
        f"Built seamless Main Menu loop: {n_frames} frames ({width}x{height} @ {fps:.1f} fps, "
        f"{n_frames / fps:.2f}s, crossfade={k_fade}f) -> {out_dir} ({total_bytes / (1024 * 1024):.2f} MB)"
    )
    return 0


def generate_test_loop(args: argparse.Namespace) -> int:
    """Synthesize a clean, pixel-seamless 1920x1080@24fps twilight FantisFactory test loop."""
    fps = float(args.fps)
    width = int(args.width)
    height = int(args.height)
    n_frames = max(24, int(round(args.duration * fps)))

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("frame_*.jpg"):
        old.unlink()

    # Precompute static twilight citadel silhouette + warm lantern glow base plate (fast & crisp).
    xs = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]

    # Twilight indigo -> warm amber horizon gradient
    top_rgb = np.array([15.0, 20.0, 38.0], dtype=np.float32)
    mid_rgb = np.array([42.0, 32.0, 56.0], dtype=np.float32)
    hor_rgb = np.array([156.0, 88.0, 44.0], dtype=np.float32)

    t1 = np.clip(ys / 0.62, 0.0, 1.0)[:, :, None]
    t2 = np.clip((ys - 0.50) / 0.50, 0.0, 1.0)[:, :, None]
    sky = top_rgb * (1.0 - t1) + mid_rgb * t1
    sky = sky * (1.0 - t2 * 0.85) + hor_rgb * (t2 * 0.85)

    # Subtle glowing moon/aether sun halo on upper right (balancing left-side Main Menu UI)
    dx_s = (xs - 0.72) * (width / float(height))
    dy_s = ys - 0.30
    sun_r = np.sqrt(dx_s * dx_s + dy_s * dy_s)
    halo = np.exp(-sun_r * sun_r * 16.0)[:, :, None]
    sky = sky + halo * np.array([75.0, 118.0, 140.0], dtype=np.float32)

    # Draw stylized citadel canyon & bridge silhouettes onto the base plate
    base_img = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(base_img)

    # Distant spires & windmill horizon
    horizon_y = int(height * 0.72)
    draw.rectangle([0, horizon_y, width, height], fill=(16, 14, 22))
    # Left citadel tower silhouette
    draw.polygon(
        [
            (0, height),
            (0, int(height * 0.14)),
            (int(width * 0.17), int(height * 0.22)),
            (int(width * 0.22), int(height * 0.68)),
            (int(width * 0.26), height),
        ],
        fill=(18, 16, 26),
    )
    # Right guildhall & spires silhouette
    draw.polygon(
        [
            (width, height),
            (width, int(height * 0.10)),
            (int(width * 0.78), int(height * 0.18)),
            (int(width * 0.72), int(height * 0.70)),
            (int(width * 0.68), height),
        ],
        fill=(20, 17, 27),
    )
    # Overhead dual sky-bridge viaduct silhouettes
    draw.polygon(
        [
            (int(width * 0.14), int(height * 0.26)),
            (int(width * 0.84), int(height * 0.22)),
            (int(width * 0.84), int(height * 0.26)),
            (int(width * 0.14), int(height * 0.30)),
        ],
        fill=(26, 22, 34),
    )
    draw.polygon(
        [
            (int(width * 0.20), int(height * 0.42)),
            (int(width * 0.77), int(height * 0.39)),
            (int(width * 0.77), int(height * 0.42)),
            (int(width * 0.20), int(height * 0.45)),
        ],
        fill=(28, 24, 36),
    )
    # Warm lit arched guildhall windows
    for wy in (0.34, 0.46, 0.58):
        for wx in (0.80, 0.85, 0.90, 0.95):
            x0 = int(width * wx)
            y0 = int(height * wy)
            draw.rounded_rectangle([x0, y0, x0 + 34, y0 + 56], radius=12, fill=(235, 162, 72))

    # Discreet bottom-right test banner note
    try:
        font = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    draw.text(
        (width - 545, height - 36),
        "FANTISFACTORY MAIN MENU TEST LOOP (SWAP WITH OBS CLIP)",
        fill=(220, 195, 145),
        font=font,
    )

    base_arr = np.asarray(base_img, dtype=np.float32)
    mask = make_scrim_and_vignette_mask(width, height, args.left_scrim, args.vignette)

    # Pre-seeded seamless periodic embers & belt beacons (exact integer cycle counts!)
    rng = np.random.default_rng(42)
    n_embers = 44
    ember_x0 = rng.uniform(0.18, 0.94, n_embers)
    ember_y0 = rng.uniform(0.0, 1.0, n_embers)
    ember_speed_y = rng.choice([1.0, 2.0], size=n_embers)  # Integer loops per 12s!
    ember_sway_amp = rng.uniform(0.008, 0.024, n_embers)
    ember_phase = rng.uniform(0.0, 2.0 * math.pi, n_embers)
    ember_size = rng.uniform(3.0, 7.0, n_embers)
    ember_cyan = rng.random(n_embers) > 0.65

    # Orrery / Windmill hub at (0.72 W, 0.30 H)
    hub_x = int(width * 0.72)
    hub_y = int(height * 0.30)

    total_bytes = 0
    for i in range(n_frames):
        phase = 2.0 * math.pi * (i / float(n_frames))  # Strictly 2*pi periodic!
        pulse = 0.88 + 0.12 * math.sin(phase * 2.0)

        frame = Image.fromarray(np.clip(base_arr * pulse, 0, 255).astype(np.uint8), mode="RGB")
        fd = ImageDraw.Draw(frame, "RGBA")

        # Rotating Aether Wind Spire / Celestial Orrery rings (integer revolutions per loop!)
        for ring_r, col in ((135, (110, 215, 245, 95)), (185, (235, 180, 90, 80))):
            fd.ellipse([hub_x - ring_r, hub_y - ring_r, hub_x + ring_r, hub_y + ring_r], outline=col, width=3)
        for blade in range(4):
            ang = phase + blade * (math.pi / 2.0)  # Exact 1 revolution / loop -> 4-fold seamless
            bx = hub_x + int(math.cos(ang) * 185)
            by = hub_y + int(math.sin(ang) * 185)
            fd.line([(hub_x, hub_y), (bx, by)], fill=(245, 200, 120, 185), width=6)

        # Glowing streaming items along both overhead sky-bridges (periodic integer spacing)
        for lane_idx, (x_start, x_end, y_s, y_e, color, count) in enumerate([
            (0.16, 0.82, 0.255, 0.215, (90, 225, 255, 235), 14),
            (0.22, 0.75, 0.415, 0.385, (255, 182, 72, 235), 11),
        ]):
            shift = (i / float(n_frames)) * 2.0  # 2 full item intervals per loop
            for k in range(count):
                u = ((k + shift) % count) / float(count)
                px = int(width * (x_start + (x_end - x_start) * u))
                py = int(height * (y_s + (y_e - y_s) * u))
                fd.ellipse([px - 7, py - 5, px + 7, py + 5], fill=color)

        # Rising golden & arcane embers (strictly periodic in Y & X)
        for e in range(n_embers):
            u = (ember_y0[e] - (i / float(n_frames)) * ember_speed_y[e]) % 1.0
            ex = int(width * (ember_x0[e] + ember_sway_amp[e] * math.sin(phase * 2.0 + ember_phase[e])))
            ey = int(height * u)
            rad = ember_size[e] * (0.75 + 0.25 * math.sin(phase * 3.0 + ember_phase[e]))
            col = (105, 230, 255, 210) if ember_cyan[e] else (255, 175, 72, 210)
            fd.ellipse([ex - rad, ey - rad, ex + rad, ey + rad], fill=col)

        final_arr = apply_mask_rgb(np.asarray(frame, dtype=np.float32), mask)
        out_fp = out_dir / f"frame_{i:04d}.jpg"
        Image.fromarray(final_arr, mode="RGB").save(
            out_fp,
            format="JPEG",
            quality=int(args.quality),
            optimize=True,
            subsampling=2,
        )
        total_bytes += out_fp.stat().st_size

    meta = {
        "version": 1,
        "fps": fps,
        "width": width,
        "height": height,
        "frameCount": n_frames,
        "crossfadeFrames": 0,
        "source": "generated_test_loop",
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    if not args.no_qa:
        build_contact_sheet(out_dir, n_frames, Path(args.contact_png))
        encode_preview_mp4(out_dir, fps, Path(args.preview_mp4))

    print(
        f"Generated seamless test Main Menu loop: {n_frames} frames ({width}x{height} @ {fps:.1f} fps, "
        f"{n_frames / fps:.2f}s) -> {out_dir} ({total_bytes / (1024 * 1024):.2f} MB)"
    )
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", type=str, help="Path to raw OBS/gameplay recording (.mkv/.mp4)")
    src.add_argument(
        "--generate-test-loop",
        action="store_true",
        help="Generate a seamless animated FantisFactory twilight test loop",
    )
    p.add_argument("--start", type=float, default=2.0, help="Start offset in seconds (default: 2.0)")
    p.add_argument("--duration", type=float, default=12.0, help="Loop duration in seconds (default: 12.0)")
    p.add_argument("--crossfade", type=float, default=2.0, help="Overlap dissolve seconds (default: 2.0)")
    p.add_argument("--fps", type=float, default=24.0, help="Output framerate (default: 24.0)")
    p.add_argument("--width", type=int, default=1920, help="Output width (default: 1920)")
    p.add_argument("--height", type=int, default=1080, help="Output height (default: 1080)")
    p.add_argument("--quality", type=int, default=86, help="JPEG quality 60..95 (default: 86)")
    p.add_argument("--subsampling", type=int, choices=[0, 1, 2], default=2, help="JPEG chroma subsampling: 0=4:4:4, 1=4:2:2, 2=4:2:0 (default: 2)")
    p.add_argument("--left-scrim", type=float, default=0.30, help="Left-edge dark scrim 0..0.7 (default: 0.30)")
    p.add_argument("--vignette", type=float, default=0.18, help="Subtle edge vignette 0..0.5 (default: 0.18)")
    p.add_argument("--out-dir", type=str, default=str(DEFAULT_OUT_DIR), help="Target frames directory")
    p.add_argument("--preview-mp4", type=str, default=str(DEFAULT_PREVIEW_MP4), help="Preview MP4 output path")
    p.add_argument("--contact-png", type=str, default=str(DEFAULT_CONTACT_PNG), help="QA contact sheet output path")
    p.add_argument("--no-qa", action="store_true", help="Skip preview MP4 and QA contact sheet generation")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.generate_test_loop:
        return generate_test_loop(args)
    return process_input_video(args)


if __name__ == "__main__":
    raise SystemExit(main())
