#!/usr/bin/env python3
"""Master all FantisFactory acoustic SFX from verified CC0/CC-BY recordings.

Outputs 48 kHz, 16-bit signed PCM mono WAVs under assets/audio/sfx_mastered/{Keep,Equipment,Machines,Logistics}/
with seamless equal-power crossfade loops, loudness normalization, peak safety limiting, and --verify QA.
"""

from __future__ import annotations

import argparse
import dataclasses
import math
import re
import subprocess
import sys
import wave
from pathlib import Path
from typing import Callable

import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
SFX_RAW_DIR = REPO_ROOT / "assets" / "audio" / "sfx_raw"
SFX_MASTERED_DIR = REPO_ROOT / "assets" / "audio" / "sfx_mastered"
SR = 48000


@dataclasses.dataclass(frozen=True)
class MasteredSfxSpec:
    rel_out: str
    target_lufs: float
    is_loop: bool
    builder: Callable[[], np.ndarray]


def _ffmpeg_decode(
    rel_path: str,
    start_s: float = 0.0,
    dur_s: float | None = None,
    filters: str | None = None,
) -> np.ndarray:
    src = SFX_RAW_DIR / rel_path
    if not src.exists():
        raise FileNotFoundError(f"Missing raw SFX source: {src}")

    cmd = ["ffmpeg", "-v", "error"]
    if start_s > 0.0:
        cmd.extend(["-ss", f"{start_s:.4f}"])
    cmd.extend(["-i", str(src)])
    if dur_s is not None:
        cmd.extend(["-t", f"{dur_s:.4f}"])
    filter_chain = ["aformat=sample_fmts=flt:channel_layouts=mono", f"aresample={SR}"]
    if filters:
        filter_chain.insert(0, filters)
    cmd.extend(["-af", ",".join(filter_chain), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"])

    raw = subprocess.check_output(cmd)
    arr = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    if arr.size == 0:
        raise RuntimeError(f"Decoded empty audio from {rel_path} (start={start_s}, dur={dur_s})")
    arr = arr - np.mean(arr)
    return arr


def _trim_or_pad(arr: np.ndarray, length: int) -> np.ndarray:
    if arr.size >= length:
        return arr[:length].copy()
    out = np.zeros(length, dtype=np.float64)
    out[: arr.size] = arr
    return out


def _place_layer(base: np.ndarray, layer: np.ndarray, offset_s: float = 0.0, gain: float = 1.0) -> np.ndarray:
    offset_n = max(0, int(round(offset_s * SR)))
    if offset_n >= base.size:
        return base
    end_n = min(base.size, offset_n + layer.size)
    count = end_n - offset_n
    out = base.copy()
    out[offset_n:end_n] += layer[:count] * gain
    return out


def _apply_fades(arr: np.ndarray, fade_in_s: float = 0.005, fade_out_s: float = 0.04) -> np.ndarray:
    out = arr.copy()
    fi = min(out.size // 2, max(0, int(round(fade_in_s * SR))))
    fo = min(out.size // 2, max(0, int(round(fade_out_s * SR))))
    if fi > 1:
        t = np.linspace(0.0, 1.0, fi, endpoint=False)
        out[:fi] *= np.sin(0.5 * math.pi * t)
    if fo > 1:
        t = np.linspace(1.0, 0.0, fo, endpoint=False)
        out[-fo:] *= np.sin(0.5 * math.pi * t)
    return out


def _tile_with_xfade(seg: np.ndarray, needed_samples: int, xfade_s: float = 0.25) -> np.ndarray:
    """Extend a short segment cleanly using equal-power crossfades between repetitions."""
    xf = min(seg.size // 4, max(64, int(round(xfade_s * SR))))
    step = seg.size - xf
    if step <= xf:
        raise RuntimeError(f"Segment too short to tile with xfade: {seg.size} samples")
    chunks = [seg[:step].copy()]
    tail = seg[step:].copy()
    t = np.linspace(0.0, 1.0, xf, endpoint=False)
    fade_out = np.cos(0.5 * math.pi * t)
    fade_in = np.sin(0.5 * math.pi * t)
    total = step
    while total + seg.size < needed_samples + xf:
        blend = tail * fade_out + seg[:xf] * fade_in
        chunks.append(blend)
        mid = seg[xf:step].copy()
        chunks.append(mid)
        tail = seg[step:].copy()
        total += xf + mid.size
    blend = tail * fade_out + seg[:xf] * fade_in
    chunks.append(blend)
    chunks.append(seg[xf:].copy())
    joined = np.concatenate(chunks)
    return joined[:needed_samples].copy()


def _make_seamless_loop_from_slice(seg: np.ndarray, loop_dur_s: float, xfade_s: float = 1.2) -> np.ndarray:
    """Create a sample-accurate zero-click loop of length loop_dur_s from a longer continuous recording.

    `seg` must be at least `loop_dur_s + xfade_s` seconds long. Picks a nearby low-derivative
    zero crossing for the loop split, then blends pre-roll into the end with equal-power sin/cos.
    """
    L = int(round(loop_dur_s * SR))
    X = int(round(xfade_s * SR))
    margin = min(600, max(0, seg.size - (L + X) - 1))
    if seg.size < L + X:
        seg = _tile_with_xfade(seg, L + X + 400, xfade_s=min(0.35, (seg.size / float(SR)) * 0.22))
        margin = min(350, max(0, seg.size - (L + X) - 1))

    best_shift = 0
    if margin > 16:
        # Pick split index k = X + shift minimizing sample amplitude and slope between k-1 and k
        lo = X
        hi = X + margin
        amp = np.abs(seg[lo:hi]) + np.abs(seg[lo - 1 : hi - 1])
        slope = 2.0 * np.abs(seg[lo:hi] - seg[lo - 1 : hi - 1])
        best_shift = int(np.argmin(amp + slope))

    pre = seg[best_shift : best_shift + X]
    body = seg[best_shift + X : best_shift + X + L].copy()
    t = np.linspace(0.0, 1.0, X, endpoint=False)
    body[L - X :] = body[L - X :] * np.cos(0.5 * math.pi * t) + pre * np.sin(0.5 * math.pi * t)
    return body - np.mean(body)


def _stabilize_loop_seam(arr: np.ndarray, bridge_samples: int = 32) -> np.ndarray:
    """Apply a sub-millisecond boundary relaxation so multi-layer mix wrap delta is < -55 dBFS."""
    out = arr.copy()
    if out.size <= bridge_samples * 4:
        return out
    midpoint = 0.5 * (out[0] + out[-1])
    # Smoothly ease the first and last 32 samples (< 0.67 ms, completely inaudible) toward shared midpoint
    for k in range(bridge_samples):
        w = 0.5 * (1.0 + math.cos(math.pi * k / float(bridge_samples)))
        out[k] = out[k] * (1.0 - w) + midpoint * w
        out[-1 - k] = out[-1 - k] * (1.0 - w) + midpoint * w
    return out - np.mean(out)


def _decode_loop_source(
    rel_path: str,
    steady_start_s: float,
    loop_dur_s: float = 10.0,
    xfade_s: float = 1.2,
    filters: str | None = None,
) -> np.ndarray:
    pre_start = max(0.0, steady_start_s - xfade_s)
    actual_xfade = steady_start_s - pre_start
    total_dur = loop_dur_s + actual_xfade + 0.15
    seg = _ffmpeg_decode(rel_path, start_s=pre_start, dur_s=total_dur, filters=filters)
    if actual_xfade < xfade_s * 0.5:
        return _make_seamless_loop_from_slice(seg, loop_dur_s, xfade_s=0.6)
    return _make_seamless_loop_from_slice(seg, loop_dur_s, xfade_s=actual_xfade)


def _soft_limit(arr: np.ndarray, ceiling_db: float = -0.8) -> np.ndarray:
    ceil = 10.0 ** (ceiling_db / 20.0)
    knee = ceil * 0.72
    out = arr.copy()
    abs_x = np.abs(out)
    over = abs_x > knee
    if np.any(over):
        excess = (abs_x[over] - knee) / max(1e-6, ceil - knee)
        compressed = knee + (ceil - knee) * np.tanh(excess)
        out[over] = np.sign(out[over]) * compressed
    peak = float(np.max(np.abs(out)))
    if peak > ceil:
        out *= (ceil * 0.995) / peak
    return out


def _measure_ebur128(samples: np.ndarray) -> float | None:
    """Measure integrated LUFS using ffmpeg ebur128 over float32 pipe."""
    f32 = samples.astype(np.float32).tobytes()
    proc = subprocess.run(
        ["ffmpeg", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0", "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        input=f32,
        capture_output=True,
        check=True,
    )
    stderr = proc.stderr.decode("utf-8", errors="replace")
    matches = re.findall(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", stderr)
    if not matches:
        return None
    val = float(matches[-1])
    if val <= -68.0:
        return None
    return val


def _normalize_lufs(samples: np.ndarray, target_lufs: float, is_loop: bool) -> np.ndarray:
    arr = samples.astype(np.float64) - np.mean(samples)
    # Initial peak sanity before loudness measurement so ffmpeg operates in comfortable range
    pk0 = float(np.max(np.abs(arr)))
    if pk0 <= 1e-7:
        raise RuntimeError("Generated silent buffer before normalization")
    if pk0 > 0.95 or pk0 < 0.05:
        arr *= 0.35 / pk0

    dur_s = arr.size / SR
    lufs = _measure_ebur128(arr) if dur_s >= 0.65 else None

    if lufs is not None:
        gain_db = target_lufs - lufs
        # Clamp extreme boost on decaying tails (bells, chords) while still bringing loops tightly to target
        if not is_loop:
            gain_db = min(gain_db, 18.0)
        arr *= 10.0 ** (gain_db / 20.0)
    else:
        # Short one-shot (< 0.65s): compute active RMS across samples > 10% of peak
        pk = float(np.max(np.abs(arr)))
        active = arr[np.abs(arr) >= pk * 0.08]
        if active.size < 64:
            active = arr
        rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(active ** 2))) + 1e-12)
        target_rms_db = target_lufs - 3.0
        gain_db = min(22.0, target_rms_db - rms_db)
        arr *= 10.0 ** (gain_db / 20.0)

    # First safety pass
    arr = _soft_limit(arr, ceiling_db=-0.8)

    # Second calibration pass for loops and steady signals if limiter attenuated headroom slightly
    if is_loop and dur_s >= 1.0:
        lufs2 = _measure_ebur128(arr)
        if lufs2 is not None and abs(target_lufs - lufs2) > 0.35:
            corr_db = max(-6.0, min(6.0, target_lufs - lufs2))
            arr = _soft_limit(arr * (10.0 ** (corr_db / 20.0)), ceiling_db=-0.8)
        arr = _stabilize_loop_seam(arr, 48)

    # Re-apply micro fade-out ONLY for one-shots (never fade loops, keep continuous wrap!)
    if not is_loop:
        arr = _apply_fades(arr, fade_in_s=0.002, fade_out_s=0.025)
    return arr


def _write_pcm16_wav(out_path: Path, samples: np.ndarray) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# Acoustic Sound Recipes (Grounded in Verified Probe Timestamps)
# ---------------------------------------------------------------------------

def build_keep_guild_bell() -> np.ndarray:
    # Single deep majestic distant guild bell toll with natural 6.2s stone hall/courtyard decay
    marcelo = _ffmpeg_decode(
        "bell_sounds_marcelo.mp3",
        start_s=7.82,
        dur_s=6.05,
        filters="asetrate=44100*0.812,aresample=48000,lowpass=f=2400,highpass=f=85",
    )
    cloche = _ffmpeg_decode(
        "cloche_sainte_marie.ogg",
        start_s=8.65,
        dur_s=2.15,
        filters="lowpass=f=2200,highpass=f=100",
    )
    mix = _trim_or_pad(marcelo, int(6.2 * SR))
    mix = _place_layer(mix, cloche, offset_s=0.004, gain=0.28)
    return _apply_fades(mix, fade_in_s=0.008, fade_out_s=0.85)


def build_axe_equip_01() -> np.ndarray:
    wood = _ffmpeg_decode("100_wood_metal/wood_misc_01.ogg", dur_s=0.45)
    iron = _ffmpeg_decode("100_wood_metal/tools_01.ogg", dur_s=0.45, filters="highpass=f=180")
    out = np.zeros(int(0.55 * SR), dtype=np.float64)
    out = _place_layer(out, wood, 0.0, 0.85)
    out = _place_layer(out, iron, 0.05, 0.55)
    return _apply_fades(out, 0.003, 0.06)


def build_axe_equip_02() -> np.ndarray:
    wood = _ffmpeg_decode("100_wood_metal/wood_close_01.ogg", dur_s=0.42)
    iron = _ffmpeg_decode("100_wood_metal/tools_02.ogg", dur_s=0.45, filters="highpass=f=180")
    out = np.zeros(int(0.52 * SR), dtype=np.float64)
    out = _place_layer(out, wood, 0.0, 0.85)
    out = _place_layer(out, iron, 0.04, 0.50)
    return _apply_fades(out, 0.003, 0.06)


def build_axe_unequip_01() -> np.ndarray:
    wood = _ffmpeg_decode("100_wood_metal/wood_close_02.ogg", dur_s=0.42, filters="lowpass=f=4500")
    leather = _ffmpeg_decode("100_wood_metal/misc_04.ogg", dur_s=0.40, filters="lowpass=f=3200")
    out = np.zeros(int(0.50 * SR), dtype=np.float64)
    out = _place_layer(out, wood, 0.0, 0.75)
    out = _place_layer(out, leather, 0.04, 0.45)
    return _apply_fades(out, 0.004, 0.08)


def _build_axe_swing_variant(wind_file: str, rustle_file: str, rate_mul: float, dur_s: float) -> np.ndarray:
    wind = _ffmpeg_decode(
        wind_file,
        start_s=0.25,
        dur_s=dur_s,
        filters=f"asetrate={SR}*{rate_mul:.3f},aresample={SR},bandpass=f=520:w=650",
    )
    leaf = _ffmpeg_decode(
        rustle_file,
        start_s=0.05,
        dur_s=dur_s * 0.85,
        filters="bandpass=f=1100:w=1400",
    )
    out = _trim_or_pad(wind, int(dur_s * SR))
    out = _place_layer(out, leaf, offset_s=0.02, gain=0.40)
    # Shape symmetric aerodynamic arc swell (fast rush peak at ~38%)
    n = out.size
    peak_idx = int(n * 0.35)
    env = np.empty(n, dtype=np.float64)
    env[:peak_idx] = np.sin(0.5 * math.pi * np.linspace(0.0, 1.0, peak_idx)) ** 0.7
    env[peak_idx:] = np.cos(0.5 * math.pi * np.linspace(0.0, 1.0, n - peak_idx)) ** 1.4
    return out * env


def _build_axe_chop_variant(chop_start_s: float, wood_hit_file: str, crack_file: str) -> np.ndarray:
    chop = _ffmpeg_decode("chopping_tree_rockseller.ogg", start_s=chop_start_s, dur_s=0.82, filters="highpass=f=55")
    hit = _ffmpeg_decode(f"100_wood_metal/{wood_hit_file}", dur_s=0.35, filters="highpass=f=90")
    crack = _ffmpeg_decode(f"100_wood_metal/{crack_file}", dur_s=0.28, filters="highpass=f=120")
    out = _trim_or_pad(chop, int(0.85 * SR))
    out = _place_layer(out, hit, offset_s=0.004, gain=0.48)
    out = _place_layer(out, crack, offset_s=0.012, gain=0.28)
    return _apply_fades(out, 0.002, 0.14)


def build_axe_tree_fell_01() -> np.ndarray:
    fall = _ffmpeg_decode("chop_tree_fall_kheetor.ogg", start_s=0.0, dur_s=2.55, filters="highpass=f=45")
    brk = _ffmpeg_decode("100_wood_metal/wood_breaking_01.ogg", dur_s=0.55)
    canopy = _ffmpeg_decode("rustle/rustle/rustle04.flac", start_s=0.1, dur_s=1.4, filters="lowpass=f=4800")
    out = _trim_or_pad(fall, int(2.65 * SR))
    out = _place_layer(out, brk, offset_s=0.05, gain=0.45)
    out = _place_layer(out, canopy, offset_s=0.95, gain=0.45)
    return _apply_fades(out, 0.005, 0.25)


def build_axe_tree_fell_02() -> np.ndarray:
    fall = _ffmpeg_decode(
        "chop_tree_fall_kheetor.ogg",
        start_s=0.20,
        dur_s=2.35,
        filters=f"asetrate=48000*0.92,aresample={SR},highpass=f=45",
    )
    brk = _ffmpeg_decode("100_wood_metal/wood_breaking_02.ogg", dur_s=0.55)
    wood_f = _ffmpeg_decode("100_wood_metal/wood_falling_05.ogg", dur_s=0.65)
    canopy = _ffmpeg_decode("rustle/rustle/rustle07.flac", start_s=0.15, dur_s=1.3, filters="lowpass=f=4500")
    out = np.zeros(int(2.55 * SR), dtype=np.float64)
    out = _place_layer(out, brk, offset_s=0.0, gain=0.65)
    out = _place_layer(out, fall, offset_s=0.10, gain=0.95)
    out = _place_layer(out, wood_f, offset_s=1.35, gain=0.40)
    out = _place_layer(out, canopy, offset_s=0.80, gain=0.40)
    return _apply_fades(out, 0.005, 0.25)


def build_axe_brush_01() -> np.ndarray:
    r = _ffmpeg_decode("rustle/rustle/rustle01.flac", dur_s=0.72, filters="highpass=f=240")
    lv = _ffmpeg_decode("steps/leaves01.ogg", dur_s=0.38, filters="highpass=f=220")
    wh = _ffmpeg_decode("100_wood_metal/wood_misc_05.ogg", dur_s=0.28, filters="highpass=f=300")
    out = _trim_or_pad(r, int(0.75 * SR))
    out = _place_layer(out, lv, 0.0, 0.55)
    out = _place_layer(out, wh, 0.0, 0.30)
    return _apply_fades(out, 0.004, 0.14)


def build_axe_brush_02() -> np.ndarray:
    r = _ffmpeg_decode("rustle/rustle/rustle05.flac", dur_s=0.72, filters="highpass=f=240")
    lv = _ffmpeg_decode("steps/leaves02.ogg", dur_s=0.44, filters="highpass=f=220")
    wh = _ffmpeg_decode("100_wood_metal/wood_misc_08.ogg", dur_s=0.28, filters="highpass=f=300")
    out = _trim_or_pad(r, int(0.75 * SR))
    out = _place_layer(out, lv, 0.0, 0.55)
    out = _place_layer(out, wh, 0.0, 0.30)
    return _apply_fades(out, 0.004, 0.14)


def build_axe_hit_stone_01() -> np.ndarray:
    metal = _ffmpeg_decode(
        "100_wood_metal/metal_hit_02.ogg",
        dur_s=0.42,
        filters=f"asetrate=48000*0.86,aresample={SR},highpass=f=120",
    )
    stone = _ffmpeg_decode("steps/stone01.ogg", dur_s=0.28, filters="highpass=f=140")
    clink = _ffmpeg_decode("wood_metal_v2/wood_and_metal_vol.2/metal4.aif", dur_s=0.45, filters="bandpass=f=1800:w=2000")
    out = np.zeros(int(0.48 * SR), dtype=np.float64)
    out = _place_layer(out, metal, 0.0, 0.85)
    out = _place_layer(out, stone, 0.0, 0.65)
    out = _place_layer(out, clink, 0.003, 0.25)
    return _apply_fades(out, 0.002, 0.10)


# --- Machine & Logistics Loops / One-Shots ---

def build_hearth_burn_loop() -> np.ndarray:
    camp = _decode_loop_source("campfire_glaneur.ogg", 12.0, 12.0, 1.4, "highpass=f=70,lowpass=f=6800")
    hearth = _decode_loop_source("fireplace_starninjas.wav", 6.0, 12.0, 1.4, "highpass=f=60,lowpass=f=6200")
    crackle = _decode_loop_source("fire_crackling_stoner.wav", 0.3, 12.0, 0.4, "highpass=f=450")
    return camp * 0.55 + hearth * 0.55 + crackle * 0.18


def build_bloomery_active_loop() -> np.ndarray:
    forge = _decode_loop_source("wws_fire_of_the_forge.ogg", 4.0, 10.0, 1.2, "highpass=f=55,lowpass=f=7000")
    bellows = _decode_loop_source("wws_blacksmith_bellows.ogg", 22.0, 10.0, 1.2, "highpass=f=65,lowpass=f=5500")
    hearth = _decode_loop_source("campfire_glaneur.ogg", 16.0, 10.0, 1.2, "highpass=f=70,lowpass=f=3600")
    return forge * 0.58 + bellows * 0.44 + hearth * 0.22


def build_bloomery_idle_loop() -> np.ndarray:
    bed = _decode_loop_source("wws_fire_of_the_forge.ogg", 3.5, 12.0, 1.4, "highpass=f=55,lowpass=f=1600")
    draft = _decode_loop_source("fireplace_starninjas.wav", 8.0, 12.0, 1.4, "highpass=f=75,lowpass=f=1800")
    return bed * 0.60 + draft * 0.42


def build_sawmill_active_loop() -> np.ndarray:
    gear = _decode_loop_source("wws_wooden_bevel_gear_mono.ogg", 16.0, 12.0, 1.4, "highpass=f=55,lowpass=f=2600")
    crank = _decode_loop_source("wws_crankwheel.ogg", 4.2, 12.0, 1.2, "highpass=f=85,lowpass=f=3600")
    press = _decode_loop_source("wws_spring_hammer_small.ogg", 14.0, 12.0, 1.4, "highpass=f=60,lowpass=f=4200")
    shape = _decode_loop_source("wws_wheelwright_chiseling.ogg", 16.0, 12.0, 1.2, "highpass=f=140,lowpass=f=4800")
    return gear * 0.52 + crank * 0.34 + press * 0.30 + shape * 0.20


def build_timber_auger_active_loop() -> np.ndarray:
    roll = _decode_loop_source("sfx_loops/rolling.ogg", 0.3, 10.0, 0.25, "highpass=f=50,lowpass=f=1800")
    gear = _decode_loop_source("wws_wooden_bevel_gear_mono.ogg", 16.0, 10.0, 1.2, "highpass=f=55,lowpass=f=480")
    crank = _decode_loop_source("wws_crankwheel.ogg", 4.2, 10.0, 1.0, "highpass=f=85,lowpass=f=2800")
    return roll * 0.50 + gear * 0.48 + crank * 0.28


def build_hand_dredge_active_loop() -> np.ndarray:
    crank = _decode_loop_source("wws_crankwheel.ogg", 4.2, 10.0, 1.0, "highpass=f=80,lowpass=f=6000")
    chisel = _decode_loop_source("wws_wheelwright_chiseling.ogg", 16.0, 10.0, 1.0, "highpass=f=140,lowpass=f=5200")
    return crank * 0.65 + chisel * 0.30


def build_windmill_timber_loop() -> np.ndarray:
    gear = _decode_loop_source("wws_wooden_bevel_gear.ogg", 24.0, 12.0, 1.5, "highpass=f=55,lowpass=f=4200")
    wind = _decode_loop_source("wind_whoosh_loop.ogg", 1.2, 12.0, 0.8, "highpass=f=70,lowpass=f=2400")
    return gear * 0.65 + wind * 0.42


def build_windmill_brake() -> np.ndarray:
    slam = _ffmpeg_decode("100_wood_metal/wood_slam_01.ogg", dur_s=0.45, filters="lowpass=f=4200")
    squeak = _ffmpeg_decode("100_wood_metal/wood_squeak_01.ogg", dur_s=0.48, filters="lowpass=f=3600")
    latch = _ffmpeg_decode("100_wood_metal/lock_open_01.ogg", dur_s=0.50, filters="lowpass=f=3800")
    out = np.zeros(int(0.75 * SR), dtype=np.float64)
    out = _place_layer(out, squeak, 0.0, 0.55)
    out = _place_layer(out, slam, 0.14, 0.85)
    out = _place_layer(out, latch, 0.18, 0.35)
    return _apply_fades(out, 0.005, 0.12)


def build_study_idle_loop() -> np.ndarray:
    hearth = _decode_loop_source("fireplace_starninjas.wav", 5.0, 12.0, 1.5, "highpass=f=90,lowpass=f=2200")
    clock = _decode_loop_source("wws_wall_clock_ticking.ogg", 8.0, 12.0, 1.2, "highpass=f=220,lowpass=f=4800")
    return hearth * 0.58 + clock * 0.42


def build_study_complete() -> np.ndarray:
    b1 = _ffmpeg_decode("clock_chime_handbells.wav", start_s=4.00, dur_s=3.60, filters="highpass=f=150")
    b2 = _ffmpeg_decode("clock_chime_handbells.wav", start_s=0.00, dur_s=3.40, filters="highpass=f=150")
    out = np.zeros(int(4.0 * SR), dtype=np.float64)
    out = _place_layer(out, b1, 0.0, 0.72)
    out = _place_layer(out, b2, 0.34, 0.48)
    return _apply_fades(out, 0.004, 0.75)


def build_spire_sendoff() -> np.ndarray:
    bell = _ffmpeg_decode(
        "bell_sounds_marcelo.mp3",
        start_s=0.00,
        dur_s=5.80,
        filters=f"asetrate=44100*0.88,aresample={SR},lowpass=f=3800,highpass=f=70",
    )
    cloche = _ffmpeg_decode("cloche_sainte_marie.ogg", start_s=8.65, dur_s=2.15, filters="lowpass=f=2800,highpass=f=90")
    chime = _ffmpeg_decode("clock_chime_handbells.wav", start_s=12.00, dur_s=4.20, filters="highpass=f=180")
    out = _trim_or_pad(bell, int(6.0 * SR))
    out = _place_layer(out, cloche, 0.01, 0.32)
    out = _place_layer(out, chime, 0.16, 0.30)
    return _apply_fades(out, 0.006, 0.90)


def build_bifrost_ascension() -> np.ndarray:
    """15.5s Thor-style Bifrost Ascension audio (charge -> sub/bell strike -> roar -> shimmer tail)."""
    dur_s = 15.5
    out = np.zeros(int(round(dur_s * SR)), dtype=np.float64)

    # 0.0-1.8s: Rising crystalline shimmer & rushing wind charge-up
    chime_rise = _ffmpeg_decode(
        "clock_chime_handbells.wav",
        start_s=2.0,
        dur_s=2.2,
        filters=f"asetrate=44100*1.12,aresample={SR},highpass=f=240",
    )
    n_rise = min(chime_rise.size, int(2.2 * SR))
    chime_rise[:n_rise] *= np.linspace(0.15, 1.0, n_rise) ** 1.6
    out = _place_layer(out, chime_rise, 0.02, 0.42)

    wind_raw = _ffmpeg_decode(
        "wind_whoosh_loop.ogg",
        start_s=0.0,
        dur_s=8.0,
        filters="highpass=f=85,lowpass=f=4800",
    )
    wind_long = _tile_with_xfade(wind_raw, out.size, 0.40)[: out.size]
    # Envelope: builds 0->1.7s, roars 1.7->12.2s, fades 12.2->15.5s
    t_ax = np.linspace(0.0, dur_s, out.size, endpoint=False)
    wind_env = np.where(
        t_ax < 1.65,
        0.10 + 0.85 * ((t_ax / 1.65) ** 1.8),
        np.where(t_ax < 12.0, 0.95 - 0.15 * ((t_ax - 1.65) / 10.35), 0.80 * np.maximum(0.0, 1.0 - (t_ax - 12.0) / 3.5) ** 1.4),
    )
    out += wind_long * wind_env * 0.45

    # 1.6-2.6s: Massive Bifrost strike impact (pitched-down church bell + cloche + sub-thump)
    bell_bass = _ffmpeg_decode(
        "zajeci_church_bell.ogg",
        start_s=0.0,
        dur_s=6.5,
        filters=f"asetrate=48000*0.58,aresample={SR},lowpass=f=1800,highpass=f=35",
    )
    out = _place_layer(out, bell_bass, 1.60, 0.78)

    bell_strike = _ffmpeg_decode(
        "bell_sounds_marcelo.mp3",
        start_s=0.0,
        dur_s=5.8,
        filters=f"asetrate=44100*0.82,aresample={SR},lowpass=f=3600,highpass=f=60",
    )
    out = _place_layer(out, bell_strike, 1.64, 0.58)

    cloche = _ffmpeg_decode(
        "cloche_sainte_marie.ogg",
        start_s=8.65,
        dur_s=2.4,
        filters="lowpass=f=2400,highpass=f=55",
    )
    out = _place_layer(out, cloche, 1.62, 0.45)

    # 1.9-12.5s: Roaring celestial energy column + harmonic shimmer bed
    roar_raw = _ffmpeg_decode(
        "wws_blower_forge.ogg",
        start_s=1.0,
        dur_s=6.0,
        filters="highpass=f=50,lowpass=f=2200",
    )
    roar_long = _tile_with_xfade(roar_raw, int(12.0 * SR), 0.35)[: int(12.0 * SR)]
    roar_env = _apply_fades(np.ones_like(roar_long), 0.45, 2.2)
    out = _place_layer(out, roar_long * roar_env, 1.65, 0.65)

    # Harmonic celestial shimmer bursts at strike + mid-column + crown expansion
    for t_off, gain in ((1.85, 0.34), (4.8, 0.28), (8.2, 0.26), (11.6, 0.24)):
        shimmer = _ffmpeg_decode(
            "clock_chime_handbells.wav",
            start_s=10.5,
            dur_s=3.8,
            filters="highpass=f=220",
        )
        out = _place_layer(out, _apply_fades(shimmer, 0.18, 1.1), t_off, gain)

    return _apply_fades(out, 0.02, 1.2)


# --- Phase 5 Ascension Console UI & 125s Grand Finale Audio ---

def build_launch_ui_click() -> np.ndarray:
    """0.30s crisp brass detent click + faint metallic tick for Launch Console dials/switches."""
    latch = _ffmpeg_decode(
        "100_wood_metal/lock_open_01.ogg",
        dur_s=0.18,
        filters=f"asetrate=48000*1.35,aresample={SR},highpass=f=260,lowpass=f=6800",
    )
    tick = _ffmpeg_decode(
        "100_wood_metal/keys_02.ogg",
        dur_s=0.14,
        filters="highpass=f=420,lowpass=f=5600",
    )
    out = np.zeros(int(0.30 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(latch, 0.001, 0.06), 0.000, 0.85)
    out = _place_layer(out, _apply_fades(tick, 0.001, 0.05), 0.012, 0.42)
    return _apply_fades(out, 0.001, 0.08)


def build_launch_ui_chime() -> np.ndarray:
    """1.35s warm crystalline handbell harmonic confirm when completing a console step."""
    c1 = _ffmpeg_decode("clock_chime_handbells.wav", start_s=4.05, dur_s=1.25, filters="highpass=f=240")
    c2 = _ffmpeg_decode(
        "clock_chime_handbells.wav",
        start_s=10.55,
        dur_s=1.15,
        filters=f"asetrate=44100*1.18,aresample={SR},highpass=f=300",
    )
    out = np.zeros(int(1.35 * SR), dtype=np.float64)
    out = _place_layer(out, c1, 0.00, 0.78)
    out = _place_layer(out, c2, 0.08, 0.52)
    return _apply_fades(out, 0.004, 0.40)


def build_launch_ui_harmonic_pulse() -> np.ndarray:
    """1.80s resonant cloche & chime swell for Launch Console ward harmonization."""
    cloche = _ffmpeg_decode("cloche_sainte_marie.ogg", start_s=8.65, dur_s=1.65, filters="lowpass=f=3200,highpass=f=120")
    chime = _ffmpeg_decode("clock_chime_handbells.wav", start_s=2.00, dur_s=1.65, filters="highpass=f=220")
    out = np.zeros(int(1.80 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(chime, 0.14, 0.55), 0.00, 0.58)
    out = _place_layer(out, _apply_fades(cloche, 0.05, 0.65), 0.12, 0.65)
    return _apply_fades(out, 0.01, 0.55)


def build_launch_ui_lever_throw() -> np.ndarray:
    """2.80s heavy iron/brass Ascension Lever throw + resonant Guild bell ignition."""
    slam = _ffmpeg_decode("100_wood_metal/metal_slam_01.ogg", dur_s=0.45, filters="highpass=f=60,lowpass=f=4500")
    latch = _ffmpeg_decode("100_wood_metal/metal_close_01.ogg", dur_s=0.35, filters="highpass=f=180")
    bell = _ffmpeg_decode(
        "zajeci_church_bell.ogg",
        start_s=0.0,
        dur_s=2.65,
        filters=f"asetrate=48000*0.78,aresample={SR},lowpass=f=3000,highpass=f=45",
    )
    chime = _ffmpeg_decode("clock_chime_handbells.wav", start_s=10.5, dur_s=2.2, filters="highpass=f=260")
    out = np.zeros(int(2.80 * SR), dtype=np.float64)
    out = _place_layer(out, slam, 0.00, 0.78)
    out = _place_layer(out, latch, 0.08, 0.50)
    out = _place_layer(out, bell, 0.10, 0.85)
    out = _place_layer(out, _apply_fades(chime, 0.10, 0.85), 0.18, 0.42)
    return _apply_fades(out, 0.003, 0.70)


def build_bifrost_finale() -> np.ndarray:
    """125.0s Phase 5 Grand Ascension soundscape synced to VO_MSG_OutroSequence."""
    dur_s = 125.0
    n_total = int(round(dur_s * SR))
    out = np.zeros(n_total, dtype=np.float64)

    # Continuous gentle wind + forge drone sculpted smoothly underneath Aldric VO
    wind_raw = _ffmpeg_decode("wind_whoosh_loop.ogg", start_s=0.0, dur_s=8.0, filters="highpass=f=70,lowpass=f=4200")
    wind_bed = _tile_with_xfade(wind_raw, n_total, 0.40)[:n_total]
    forge_raw = _ffmpeg_decode("wws_blower_forge.ogg", start_s=1.0, dur_s=6.0, filters="highpass=f=45,lowpass=f=1800")
    forge_bed = _tile_with_xfade(forge_raw, n_total, 0.35)[:n_total]

    t_ax = np.linspace(0.0, dur_s, n_total, endpoint=False)
    bed_env = np.where(
        t_ax < 2.5,
        0.10 + 0.12 * (t_ax / 2.5),
        np.where(
            t_ax < 56.0,
            0.22 + 0.12 * ((t_ax - 2.5) / 53.5),
            np.where(
                t_ax < 108.8,
                0.34 + 0.32 * ((np.maximum(0.0, t_ax - 56.0) / 52.8) ** 1.5),
                np.where(
                    t_ax < 116.0,
                    0.88 - 0.16 * ((t_ax - 108.8) / 7.2),
                    0.72 * np.maximum(0.0, 1.0 - (t_ax - 116.0) / 9.0) ** 1.6,
                ),
            ),
        ),
    )
    out += (wind_bed * 0.55 + forge_bed * 0.45) * bed_env * 0.72

    # Signature act & ward chimes (sitting mostly between VO utterances or gently underneath)
    chime_mid = _apply_fades(_ffmpeg_decode("clock_chime_handbells.wav", start_s=4.0, dur_s=3.8, filters="highpass=f=220"), 0.12, 1.0)
    chime_hi = _apply_fades(_ffmpeg_decode("clock_chime_handbells.wav", start_s=10.5, dur_s=4.2, filters="highpass=f=240"), 0.15, 1.2)
    bell_deep = _apply_fades(
        _ffmpeg_decode("zajeci_church_bell.ogg", start_s=0.0, dur_s=6.8, filters=f"asetrate=48000*0.58,aresample={SR},lowpass=f=1900,highpass=f=35"),
        0.02,
        1.8,
    )
    bell_clear = _apply_fades(
        _ffmpeg_decode("bell_sounds_marcelo.mp3", start_s=0.0, dur_s=5.8, filters=f"asetrate=44100*0.84,aresample={SR},lowpass=f=3400,highpass=f=60"),
        0.02,
        1.5,
    )
    cloche = _apply_fades(_ffmpeg_decode("cloche_sainte_marie.ogg", start_s=8.65, dur_s=2.4, filters="lowpass=f=2500,highpass=f=55"), 0.02, 0.8)

    # Act I tether strike (~1.6s) + Act II alignment chimes (~26s, 39s, 52s) + Act III Crown (~56s, 72s, 84.5s)
    for t_ev, layer, gain in (
        (1.50, chime_mid, 0.28),
        (1.80, bell_deep, 0.46),
        (26.20, cloche, 0.34),
        (26.35, chime_hi, 0.30),
        (39.00, chime_mid, 0.32),
        (51.80, bell_clear, 0.32),
        (56.10, bell_deep, 0.56),
        (56.25, chime_hi, 0.38),
        (72.10, cloche, 0.38),
        (72.25, chime_mid, 0.36),
        (84.80, bell_deep, 0.48),
        (92.00, chime_hi, 0.32),
    ):
        out = _place_layer(out, layer, t_ev, gain)

    # Act IV: 10-second countdown tonal golden pings (100..108s) + tension swell
    tick_ping = _apply_fades(
        _ffmpeg_decode("bell_sounds_marcelo.mp3", start_s=0.0, dur_s=0.95, filters=f"asetrate=44100*1.12,aresample={SR},highpass=f=280,lowpass=f=4800"),
        0.005,
        0.45,
    )
    for idx, sec in enumerate(range(100, 109)):
        out = _place_layer(out, tick_ping, float(sec), 0.18 + 0.025 * idx)
        if idx % 2 == 0:
            out = _place_layer(out, cloche, float(sec) + 0.02, 0.16 + 0.02 * idx)

    # Act V Climax (~108.9s "...ascend!"): Huge golden-prismatic Bifrost & Astral Portal eruption
    out = _place_layer(out, bell_deep, 108.90, 0.92)
    out = _place_layer(out, bell_clear, 108.95, 0.72)
    out = _place_layer(out, cloche, 108.92, 0.56)
    out = _place_layer(out, chime_hi, 109.10, 0.48)
    out = _place_layer(out, chime_mid, 111.50, 0.36)
    out = _place_layer(out, bell_clear, 112.40, 0.40)
    out = _place_layer(out, chime_hi, 115.20, 0.30)

    return _apply_fades(out, 0.05, 3.0)


def build_mason_active_loop() -> np.ndarray:
    hammer = _decode_loop_source("wws_spring_hammer_small.ogg", 14.0, 12.0, 1.4, "highpass=f=60,lowpass=f=7500")
    chisel = _decode_loop_source("wws_wheelwright_chiseling.ogg", 16.0, 12.0, 1.2, "highpass=f=100,lowpass=f=5200")
    roll = _decode_loop_source("sfx_loops/rolling.ogg", 0.3, 12.0, 0.25, "highpass=f=60,lowpass=f=2400")
    return hammer * 0.62 + chisel * 0.30 + roll * 0.28


def build_guild_kiln_active_loop() -> np.ndarray:
    furn = _decode_loop_source("wws_cer_furnace.ogg", 14.0, 12.0, 1.4, "highpass=f=55,lowpass=f=6200")
    forge = _decode_loop_source("wws_smithy_forging.ogg", 80.0, 12.0, 1.2, "highpass=f=120,lowpass=f=7500")
    return furn * 0.72 + forge * 0.35


def build_guild_kiln_idle_loop() -> np.ndarray:
    return _decode_loop_source("wws_cer_furnace.ogg", 16.0, 12.0, 1.5, "highpass=f=55,lowpass=f=1600")


def build_catapult_launch() -> np.ndarray:
    slam = _ffmpeg_decode("100_wood_metal/wood_slam_02.ogg", dur_s=0.45)
    brk = _ffmpeg_decode("100_wood_metal/wood_slam_04.ogg", dur_s=0.42, filters="lowpass=f=3200")
    twang = _ffmpeg_decode("100_wood_metal/metal_spring_01.ogg", dur_s=0.55, filters="lowpass=f=2200")
    whoosh = _build_axe_swing_variant("wind_whoosh_loop.ogg", "rustle/rustle/rustle11.flac", 0.95, 0.55)
    out = np.zeros(int(0.85 * SR), dtype=np.float64)
    out = _place_layer(out, slam, 0.0, 0.85)
    out = _place_layer(out, brk, 0.02, 0.45)
    out = _place_layer(out, twang, 0.01, 0.45)
    out = _place_layer(out, whoosh, 0.05, 0.60)
    return _apply_fades(out, 0.002, 0.12)


def build_haystack_land() -> np.ndarray:
    r1 = _ffmpeg_decode("rustle/rustle/rustle03.flac", dur_s=0.95, filters="lowpass=f=4500")
    r2 = _ffmpeg_decode("rustle/rustle/rustle06.flac", dur_s=0.95, filters="lowpass=f=4000")
    thud = _ffmpeg_decode("100_wood_metal/wood_falling_01.ogg", dur_s=0.55, filters="lowpass=f=600")
    lv = _ffmpeg_decode("steps/leaves02.ogg", dur_s=0.45)
    out = np.zeros(int(1.05 * SR), dtype=np.float64)
    out = _place_layer(out, thud, 0.0, 0.70)
    out = _place_layer(out, r1, 0.0, 0.75)
    out = _place_layer(out, r2, 0.06, 0.45)
    out = _place_layer(out, lv, 0.02, 0.40)
    return _apply_fades(out, 0.003, 0.18)


def build_belt_wood_rollers_loop() -> np.ndarray:
    # Steady rolling timber section (25.2s..29.6s) extended cleanly without silent pauses
    barrel = _decode_loop_source("wws_wooden_barrel.ogg", 25.4, 3.6, 0.5, "highpass=f=90,lowpass=f=4200")
    barrel = _tile_with_xfade(barrel, int(10.0 * SR), xfade_s=0.6)
    roll = _decode_loop_source("sfx_loops/rolling.ogg", 0.3, 10.0, 0.25, "highpass=f=90,lowpass=f=3600")
    return barrel * 0.52 + roll * 0.48


def build_belt_iron_riveted_loop() -> np.ndarray:
    return _decode_loop_source("wws_bucket_chain.ogg", 16.0, 10.0, 1.2, "highpass=f=110,lowpass=f=6200")


def build_foundry_active_loop() -> np.ndarray:
    furn = _decode_loop_source("wws_cer_furnace.ogg", 8.0, 10.0, 1.2, "highpass=f=50,lowpass=f=4500")
    blower = _decode_loop_source("wws_blower_forge.ogg", 4.8, 10.0, 1.2, "highpass=f=65,lowpass=f=5200")
    forge = _decode_loop_source("wws_fire_of_the_forge.ogg", 4.0, 10.0, 1.2, "highpass=f=140,lowpass=f=5500")
    return furn * 0.48 + blower * 0.52 + forge * 0.26


def build_waterwheel_active_loop() -> np.ndarray:
    wheel = _decode_loop_source("wws_waterwheel.ogg", 42.0, 12.0, 1.5, "highpass=f=55,lowpass=f=6500")
    mill = _decode_loop_source("wws_floating_mill_waterwheel.ogg", 12.0, 12.0, 1.4, "highpass=f=75,lowpass=f=6800")
    return wheel * 0.62 + mill * 0.45


def build_steam_boiler_active_loop() -> np.ndarray:
    coal = _decode_loop_source("wws_shoveling_coal_boiler.ogg", 8.0, 12.0, 1.4, "highpass=f=55,lowpass=f=6000")
    boil = _decode_loop_source("sfx_loops/water_boiling.ogg", 1.2, 12.0, 0.8, "highpass=f=120,lowpass=f=5500")
    hiss = _decode_loop_source("wws_steam_release.ogg", 12.0, 12.0, 1.4, "highpass=f=450,lowpass=f=6500")
    return coal * 0.55 + boil * 0.30 + hiss * 0.28


def build_steam_boiler_idle_loop() -> np.ndarray:
    fire = _decode_loop_source("wws_shoveling_coal_boiler.ogg", 72.0, 12.0, 1.5, "highpass=f=55,lowpass=f=1600")
    hiss = _decode_loop_source("wws_steam_release.ogg", 16.0, 12.0, 1.4, "bandpass=f=1800:w=2200")
    return fire * 0.72 + hiss * 0.16


def build_steam_turbine_active_loop() -> np.ndarray:
    cyl = _decode_loop_source("wws_steam_engine_three_cyl.ogg", 12.0, 12.0, 1.4, "highpass=f=50,lowpass=f=6800")
    beam = _decode_loop_source("wws_grand_junction_beam_engine.ogg", 4.0, 12.0, 1.2, "highpass=f=50,lowpass=f=4500")
    return cyl * 0.65 + beam * 0.35


def build_windmill_masonry_loop() -> np.ndarray:
    stones = _decode_loop_source("sfx_loops/rolling.ogg", 0.3, 12.0, 0.25, "highpass=f=45,lowpass=f=1400")
    shaft = _decode_loop_source("wws_wooden_bevel_gear_mono.ogg", 18.0, 12.0, 1.4, "highpass=f=45,lowpass=f=420")
    wind = _decode_loop_source("wind_whoosh_loop.ogg", 1.5, 12.0, 0.8, "highpass=f=65,lowpass=f=1800")
    return stones * 0.56 + shaft * 0.36 + wind * 0.38


def build_clockwork_pump_active_loop() -> np.ndarray:
    pump = _decode_loop_source("wws_pump.ogg", 2.0, 10.0, 1.1, "highpass=f=55,lowpass=f=6500")
    piston = _decode_loop_source("wws_steam_winding_piston.ogg", 22.0, 10.0, 1.2, "highpass=f=80,lowpass=f=5000")
    return pump * 0.65 + piston * 0.38


def build_clockwork_assembler_active_loop() -> np.ndarray:
    clock = _decode_loop_source("wws_cope_tower_clock.ogg", 12.0, 12.0, 1.4, "highpass=f=90,lowpass=f=7500")
    hammer = _decode_loop_source("wws_spring_hammer_small.ogg", 16.0, 12.0, 1.4, "highpass=f=110,lowpass=f=6000")
    return clock * 0.65 + hammer * 0.42


def build_deep_drill_active_loop() -> np.ndarray:
    drill = _decode_loop_source("wws_pneumatic_drill.ogg", 18.0, 12.0, 1.4, "highpass=f=50,lowpass=f=6000")
    hall = _decode_loop_source("wws_steam_winding_soundscape.ogg", 16.0, 12.0, 1.4, "highpass=f=60,lowpass=f=3500")
    return drill * 0.68 + hall * 0.35


def build_aether_capacitor_idle_loop() -> np.ndarray:
    # Exact 1.50s quiet-valley-to-quiet-valley clockwork cycle (14.55s..16.05s) tiled 8x = 12.0s,
    # blended with symmetric 3.0s harmonic handbell shimmer + subtle acoustic ambient shimmer
    tick_cycle = _ffmpeg_decode("wws_wall_clock_ticking.ogg", start_s=14.45, dur_s=1.70, filters="highpass=f=320,lowpass=f=4800")
    tick_cycle = _make_seamless_loop_from_slice(tick_cycle, 1.50, xfade_s=0.14)
    ticks_12s = np.tile(tick_cycle, 8)

    chime_tail = _ffmpeg_decode("clock_chime_handbells.wav", start_s=4.5, dur_s=1.55, filters="bandpass=f=480:w=360")
    chime_tail = _apply_fades(chime_tail, 0.12, 0.12)
    sym_pad = _make_seamless_loop_from_slice(np.concatenate([chime_tail[::-1], chime_tail]), 3.00, xfade_s=0.08)
    pad_12s = np.tile(sym_pad, 4)

    amb = _decode_loop_source("sfx_loops/ambient_01.ogg", 0.6, 12.0, 0.5, "bandpass=f=420:w=520")
    return ticks_12s * 0.35 + pad_12s * 0.45 + amb * 0.25


def build_pneumatic_tube_loop() -> np.ndarray:
    air = _decode_loop_source("wws_woodchips_pneumatic.ogg", 12.0, 10.0, 1.2, "highpass=f=110,lowpass=f=6000")
    hiss = _decode_loop_source("steam_hisses/steam hisses - Marker #2.wav", 0.3, 10.0, 0.4, "bandpass=f=1400:w=1800")
    return air * 0.72 + hiss * 0.22


def build_pneumatic_intake_whoosh() -> np.ndarray:
    hiss = _ffmpeg_decode("steam_hisses/steam hisses - Marker #1.wav", start_s=0.05, dur_s=0.95, filters="highpass=f=180,lowpass=f=6500")
    wind = _build_axe_swing_variant("wind_pack/wind/Wind3.ogg", "rustle/rustle/rustle10.flac", 1.15, 0.65)
    out = _trim_or_pad(hiss, int(1.05 * SR))
    out = _place_layer(out, wind, 0.0, 0.55)
    return _apply_fades(out, 0.008, 0.25)


def build_belt_clockwork_loop() -> np.ndarray:
    # Brisk 1.0s brass clockwork escapement cycle tiled 10x + steady brass gear train & chain
    tick_fast = _ffmpeg_decode(
        "wws_wall_clock_ticking.ogg",
        start_s=14.45,
        dur_s=1.70,
        filters=f"asetrate=48000*1.50,aresample={SR},highpass=f=380,lowpass=f=6800",
    )
    tick_cycle = _make_seamless_loop_from_slice(tick_fast, 1.00, xfade_s=0.09)
    ticks_10s = np.tile(tick_cycle, 10)

    gears = _decode_loop_source("wws_wooden_bevel_gear_mono.ogg", 24.0, 10.0, 1.0, "highpass=f=320,lowpass=f=5600")
    chain = _decode_loop_source("wws_bucket_chain.ogg", 60.0, 10.0, 1.0, "highpass=f=240,lowpass=f=4800")
    return ticks_10s * 0.50 + gears * 0.30 + chain * 0.28


def build_grimoire_equip() -> np.ndarray:
    """0.85s parchment flutter + leather-oak clasp snap + warm golden chime shimmer."""
    rustle = _ffmpeg_decode("rustle/rustle/rustle02.flac", start_s=0.0, dur_s=0.55, filters="highpass=f=420,lowpass=f=7200")
    clasp = _ffmpeg_decode("wood_metal_v2/wood_and_metal_vol.2/wood5.aif", start_s=0.0, dur_s=0.35, filters="highpass=f=120,lowpass=f=5200")
    chime = _ffmpeg_decode(
        "clock_chime_handbells.wav",
        start_s=2.00,
        dur_s=0.72,
        filters=f"asetrate=44100*1.18,aresample={SR},highpass=f=320",
    )
    out = np.zeros(int(0.85 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(rustle, 0.005, 0.14), 0.00, 0.72)
    out = _place_layer(out, _apply_fades(clasp, 0.003, 0.12), 0.09, 0.78)
    out = _place_layer(out, _apply_fades(chime, 0.025, 0.35), 0.11, 0.56)
    return _apply_fades(out, 0.004, 0.25)


def build_grimoire_charge() -> np.ndarray:
    """1.30s rising wind-aether vortex swell + blooming reversed bell resonance."""
    dur_s = 1.30
    n = int(round(dur_s * SR))
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    swell = (t ** 1.65) * (1.0 - 0.15 * np.maximum(0.0, t - 0.88) / 0.12)

    wind = _trim_or_pad(
        _ffmpeg_decode("wind_whoosh_loop.ogg", start_s=0.2, dur_s=dur_s, filters="highpass=f=140,lowpass=f=4800"),
        n,
    )
    bell_rev = _trim_or_pad(
        _ffmpeg_decode(
            "bell_sounds_marcelo.mp3",
            start_s=0.0,
            dur_s=1.22,
            filters=f"asetrate=44100*1.08,aresample={SR},lowpass=f=2800,highpass=f=160",
        ),
        n,
    )[::-1].copy()
    chime = _trim_or_pad(
        _ffmpeg_decode(
            "clock_chime_handbells.wav",
            start_s=4.0,
            dur_s=1.22,
            filters=f"asetrate=44100*1.25,aresample={SR},highpass=f=420",
        ),
        n,
    )
    out = (wind * 0.62 + bell_rev * 0.55 + chime * 0.42) * swell
    return _apply_fades(out, 0.04, 0.06)


def build_grimoire_detonate() -> np.ndarray:
    """0.95s authoritative arcane seal strike + high crystal ping + crisp spell snap."""
    cloche = _ffmpeg_decode("cloche_sainte_marie.ogg", start_s=8.65, dur_s=0.88, filters="highpass=f=85,lowpass=f=3800")
    chime = _ffmpeg_decode(
        "clock_chime_handbells.wav",
        start_s=10.50,
        dur_s=0.80,
        filters=f"asetrate=44100*1.36,aresample={SR},highpass=f=360",
    )
    snap = _ffmpeg_decode("rustle/rustle/rustle05.flac", start_s=0.0, dur_s=0.28, filters="highpass=f=500")
    out = np.zeros(int(0.95 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(snap, 0.002, 0.08), 0.00, 0.58)
    out = _place_layer(out, _apply_fades(cloche, 0.003, 0.42), 0.02, 0.85)
    out = _place_layer(out, _apply_fades(chime, 0.004, 0.40), 0.05, 0.68)
    return _apply_fades(out, 0.003, 0.30)


def build_spell_fireball_cast() -> np.ndarray:
    """0.90s roaring forge ignition + crisp crackling flames + airy throw whoosh."""
    flame = _ffmpeg_decode("wws_fire_of_the_forge.ogg", start_s=2.0, dur_s=0.84, filters="highpass=f=70,lowpass=f=6800")
    crackle = _ffmpeg_decode("fire_crackling_stoner.wav", start_s=1.0, dur_s=0.78, filters="highpass=f=320")
    whoosh = _ffmpeg_decode("wind_whoosh_loop.ogg", start_s=0.2, dur_s=0.72, filters="highpass=f=180,lowpass=f=5200")
    out = np.zeros(int(0.90 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(flame, 0.006, 0.38), 0.00, 0.85)
    out = _place_layer(out, _apply_fades(whoosh, 0.015, 0.32), 0.02, 0.56)
    out = _place_layer(out, _apply_fades(crackle, 0.004, 0.28), 0.04, 0.52)
    return _apply_fades(out, 0.004, 0.26)


def build_spell_venom_cast() -> np.ndarray:
    """0.85s pressurized alchemical hiss with bubbling LFO + airy throw whoosh (bell-free)."""
    hiss_a = _ffmpeg_decode("steam_hisses/steam hisses - Marker #2.wav", start_s=0.05, dur_s=0.78, filters="bandpass=f=1600:w=2200")
    hiss_b = _ffmpeg_decode("steam_hisses/steam hisses - Marker #4.wav", start_s=0.05, dur_s=0.66, filters="highpass=f=480,lowpass=f=4800")
    whoosh = _ffmpeg_decode("wind_whoosh_loop.ogg", start_s=0.25, dur_s=0.72, filters="highpass=f=140,lowpass=f=4200")
    out = np.zeros(int(0.85 * SR), dtype=np.float64)
    t_h = np.linspace(0.0, hiss_a.size / float(SR), hiss_a.size, endpoint=False)
    bubble_lfo = 0.68 + 0.32 * np.sin(2.0 * math.pi * 16.0 * t_h)
    out = _place_layer(out, _apply_fades(hiss_a * bubble_lfo, 0.01, 0.35), 0.00, 0.80)
    out = _place_layer(out, _apply_fades(whoosh, 0.015, 0.34), 0.01, 0.62)
    out = _place_layer(out, _apply_fades(hiss_b, 0.02, 0.30), 0.06, 0.48)
    return _apply_fades(out, 0.005, 0.26)


def build_spell_tempest_cast() -> np.ndarray:
    """0.80s brisk high gale whip + rush of air + sharp storm spark crackle (bell-free)."""
    gale = _ffmpeg_decode(
        "wind_whoosh_loop.ogg",
        start_s=0.4,
        dur_s=0.74,
        filters=f"asetrate=48000*1.35,aresample={SR},highpass=f=240,lowpass=f=7600",
    )
    gust = _ffmpeg_decode("wind_pack/wind/Wind3.ogg", start_s=0.2, dur_s=0.68, filters="highpass=f=160,lowpass=f=5400")
    spark = _ffmpeg_decode("fire_crackling_stoner.wav", start_s=0.6, dur_s=0.45, filters="highpass=f=2400")
    out = np.zeros(int(0.80 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(gale, 0.008, 0.28), 0.00, 0.82)
    out = _place_layer(out, _apply_fades(gust, 0.012, 0.30), 0.02, 0.58)
    out = _place_layer(out, _apply_fades(spark, 0.003, 0.18), 0.04, 0.54)
    return _apply_fades(out, 0.004, 0.24)


def build_spell_cluster_cast() -> np.ndarray:
    """0.88s blazing forge burst + airy throw whoosh + rapid ember crackle scatter (bell-free)."""
    flare = _ffmpeg_decode("wws_fire_of_the_forge.ogg", start_s=3.2, dur_s=0.78, filters="highpass=f=110,lowpass=f=6600")
    whoosh = _ffmpeg_decode("wind_whoosh_loop.ogg", start_s=0.15, dur_s=0.70, filters="highpass=f=180,lowpass=f=5200")
    out = np.zeros(int(0.88 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(flare, 0.006, 0.34), 0.00, 0.82)
    out = _place_layer(out, _apply_fades(whoosh, 0.012, 0.30), 0.01, 0.58)
    for k, start_s in enumerate((0.4, 1.1, 1.8)):
        crackle = _ffmpeg_decode("fire_crackling_stoner.wav", start_s=start_s, dur_s=0.34, filters="highpass=f=680")
        out = _place_layer(out, _apply_fades(crackle, 0.004, 0.18), k * 0.10, 0.46)
    return _apply_fades(out, 0.004, 0.26)


def build_spell_nova_cast() -> np.ndarray:
    """1.05s deep roaring solar forge surge + heavy rushing gale + radiant crackle (bell-free)."""
    forge_low = _ffmpeg_decode(
        "wws_fire_of_the_forge.ogg",
        start_s=2.0,
        dur_s=0.98,
        filters=f"asetrate=48000*0.78,aresample={SR},highpass=f=50,lowpass=f=3600",
    )
    whoosh = _ffmpeg_decode("wind_whoosh_loop.ogg", start_s=0.1, dur_s=0.90, filters="highpass=f=120,lowpass=f=5600")
    crackle = _ffmpeg_decode("fire_crackling_stoner.wav", start_s=0.8, dur_s=0.82, filters="highpass=f=420")
    out = np.zeros(int(1.05 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(forge_low, 0.006, 0.44), 0.00, 0.88)
    out = _place_layer(out, _apply_fades(whoosh, 0.015, 0.40), 0.02, 0.62)
    out = _place_layer(out, _apply_fades(crackle, 0.006, 0.34), 0.05, 0.50)
    return _apply_fades(out, 0.004, 0.34)


def build_spell_orb_stick() -> np.ndarray:
    """0.65s crystalline anchor-seal lock ping when an orb binds to rock or wall."""
    ping = _ffmpeg_decode(
        "bell_sounds_marcelo.mp3",
        start_s=0.0,
        dur_s=0.58,
        filters=f"asetrate=44100*1.25,aresample={SR},highpass=f=260",
    )
    ward = _ffmpeg_decode("cloche_sainte_marie.ogg", start_s=8.65, dur_s=0.56, filters="highpass=f=240,lowpass=f=3600")
    out = np.zeros(int(0.65 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(ping, 0.003, 0.30), 0.00, 0.72)
    out = _place_layer(out, _apply_fades(ward, 0.005, 0.28), 0.02, 0.48)
    return _apply_fades(out, 0.003, 0.22)


def build_spell_detonate_elemental() -> np.ndarray:
    """1.65s magical detonation sweetener: deep resonant boom + flame wash + crystal shimmer."""
    cloche = _ffmpeg_decode(
        "cloche_sainte_marie.ogg",
        start_s=8.65,
        dur_s=1.50,
        filters=f"asetrate=48000*0.78,aresample={SR},highpass=f=45,lowpass=f=3200",
    )
    forge = _ffmpeg_decode("wws_fire_of_the_forge.ogg", start_s=2.0, dur_s=1.35, filters="highpass=f=55,lowpass=f=6800")
    chime = _ffmpeg_decode("clock_chime_handbells.wav", start_s=10.50, dur_s=1.45, filters="highpass=f=320")
    out = np.zeros(int(1.65 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(cloche, 0.004, 0.65), 0.00, 0.85)
    out = _place_layer(out, _apply_fades(forge, 0.008, 0.55), 0.02, 0.64)
    out = _place_layer(out, _apply_fades(chime, 0.015, 0.75), 0.05, 0.48)
    return _apply_fades(out, 0.003, 0.55)


def build_spell_detonate_nova() -> np.ndarray:
    """2.80s titanic Solar Nova eruption: deep sub church bell + forge roar + celestial octave chimes."""
    bell_sub = _ffmpeg_decode(
        "zajeci_church_bell.ogg",
        start_s=0.0,
        dur_s=2.70,
        filters=f"asetrate=48000*0.55,aresample={SR},lowpass=f=2200,highpass=f=35",
    )
    forge = _ffmpeg_decode("wws_fire_of_the_forge.ogg", start_s=1.5, dur_s=2.20, filters="highpass=f=50,lowpass=f=7000")
    gale = _ffmpeg_decode("wind_whoosh_loop.ogg", start_s=0.0, dur_s=2.30, filters="highpass=f=120,lowpass=f=4500")
    chime_mid = _ffmpeg_decode("bell_sounds_marcelo.mp3", start_s=0.0, dur_s=2.40, filters="highpass=f=220")
    chime_hi = _ffmpeg_decode("clock_chime_handbells.wav", start_s=10.5, dur_s=2.40, filters="highpass=f=320")
    out = np.zeros(int(2.80 * SR), dtype=np.float64)
    out = _place_layer(out, _apply_fades(bell_sub, 0.005, 1.25), 0.00, 0.92)
    out = _place_layer(out, _apply_fades(forge, 0.010, 0.95), 0.02, 0.68)
    out = _place_layer(out, _apply_fades(gale, 0.025, 1.10), 0.05, 0.42)
    out = _place_layer(out, _apply_fades(chime_mid, 0.020, 1.20), 0.08, 0.45)
    out = _place_layer(out, _apply_fades(chime_hi, 0.030, 1.30), 0.14, 0.38)
    return _apply_fades(out, 0.004, 0.95)


SFX_SPECS: tuple[MasteredSfxSpec, ...] = (
    # Keep / Milestone
    MasteredSfxSpec("Keep/SW_FF_Keep_GuildBell.wav", -15.0, False, build_keep_guild_bell),

    # Equipment: Woodcutter's Axe
    MasteredSfxSpec("Equipment/SW_FF_Axe_Equip_01.wav", -15.0, False, build_axe_equip_01),
    MasteredSfxSpec("Equipment/SW_FF_Axe_Equip_02.wav", -15.0, False, build_axe_equip_02),
    MasteredSfxSpec("Equipment/SW_FF_Axe_Unequip_01.wav", -15.0, False, build_axe_unequip_01),
    MasteredSfxSpec("Equipment/SW_FF_Axe_Swing_01.wav", -15.0, False, lambda: _build_axe_swing_variant("wind_pack/wind/Wind3.ogg", "rustle/rustle/rustle09.flac", 0.96, 0.36)),
    MasteredSfxSpec("Equipment/SW_FF_Axe_Swing_02.wav", -15.0, False, lambda: _build_axe_swing_variant("wind_whoosh_loop.ogg", "rustle/rustle/rustle10.flac", 1.05, 0.34)),
    MasteredSfxSpec("Equipment/SW_FF_Axe_Swing_03.wav", -15.0, False, lambda: _build_axe_swing_variant("wind_pack/wind/Wind2.ogg", "rustle/rustle/rustle12.flac", 0.89, 0.38)),
    MasteredSfxSpec("Equipment/SW_FF_Axe_ChopWood_01.wav", -15.0, False, lambda: _build_axe_chop_variant(18.08, "wood_hit_01.ogg", "wood_cracking_01.ogg")),
    MasteredSfxSpec("Equipment/SW_FF_Axe_ChopWood_02.wav", -15.0, False, lambda: _build_axe_chop_variant(23.02, "wood_hit_02.ogg", "wood_cracking_02.ogg")),
    MasteredSfxSpec("Equipment/SW_FF_Axe_ChopWood_03.wav", -15.0, False, lambda: _build_axe_chop_variant(38.02, "wood_hit_03.ogg", "wood_cracking_03.ogg")),
    MasteredSfxSpec("Equipment/SW_FF_Axe_ChopWood_04.wav", -15.0, False, lambda: _build_axe_chop_variant(51.92, "wood_hit_04.ogg", "wood_cracking_04.ogg")),
    MasteredSfxSpec("Equipment/SW_FF_Axe_TreeFell_01.wav", -15.0, False, build_axe_tree_fell_01),
    MasteredSfxSpec("Equipment/SW_FF_Axe_TreeFell_02.wav", -15.0, False, build_axe_tree_fell_02),
    MasteredSfxSpec("Equipment/SW_FF_Axe_BrushClear_01.wav", -15.0, False, build_axe_brush_01),
    MasteredSfxSpec("Equipment/SW_FF_Axe_BrushClear_02.wav", -15.0, False, build_axe_brush_02),
    MasteredSfxSpec("Equipment/SW_FF_Axe_HitStone_01.wav", -15.0, False, build_axe_hit_stone_01),

    # Tier 0-2 Machines & Logistics
    MasteredSfxSpec("Machines/SW_FF_Hearth_Burn_Loop.wav", -20.0, True, build_hearth_burn_loop),
    MasteredSfxSpec("Machines/SW_FF_Bloomery_Active_Loop.wav", -20.0, True, build_bloomery_active_loop),
    MasteredSfxSpec("Machines/SW_FF_Bloomery_Idle_Loop.wav", -24.0, True, build_bloomery_idle_loop),
    MasteredSfxSpec("Machines/SW_FF_Sawmill_Active_Loop.wav", -20.0, True, build_sawmill_active_loop),
    MasteredSfxSpec("Machines/SW_FF_TimberAuger_Active_Loop.wav", -20.0, True, build_timber_auger_active_loop),
    MasteredSfxSpec("Machines/SW_FF_HandDredge_Active_Loop.wav", -20.0, True, build_hand_dredge_active_loop),
    MasteredSfxSpec("Machines/SW_FF_Windmill_Timber_Loop.wav", -24.0, True, build_windmill_timber_loop),
    MasteredSfxSpec("Machines/SW_FF_Windmill_Brake.wav", -15.0, False, build_windmill_brake),
    MasteredSfxSpec("Machines/SW_FF_Study_Idle_Loop.wav", -24.0, True, build_study_idle_loop),
    MasteredSfxSpec("Machines/SW_FF_Study_Complete.wav", -15.0, False, build_study_complete),
    MasteredSfxSpec("Machines/SW_FF_Spire_SendOff.wav", -15.0, False, build_spire_sendoff),
    MasteredSfxSpec("Machines/SW_FF_Bifrost_Ascension.wav", -14.0, False, build_bifrost_ascension),
    MasteredSfxSpec("Machines/SW_FF_Bifrost_Finale.wav", -15.5, False, build_bifrost_finale),
    MasteredSfxSpec("UI/SW_FF_LaunchUI_Click.wav", -16.0, False, build_launch_ui_click),
    MasteredSfxSpec("UI/SW_FF_LaunchUI_Chime.wav", -15.0, False, build_launch_ui_chime),
    MasteredSfxSpec("UI/SW_FF_LaunchUI_HarmonicPulse.wav", -16.0, False, build_launch_ui_harmonic_pulse),
    MasteredSfxSpec("UI/SW_FF_LaunchUI_LeverThrow.wav", -13.5, False, build_launch_ui_lever_throw),
    MasteredSfxSpec("Machines/SW_FF_Mason_Active_Loop.wav", -20.0, True, build_mason_active_loop),
    MasteredSfxSpec("Machines/SW_FF_GuildKiln_Active_Loop.wav", -20.0, True, build_guild_kiln_active_loop),
    MasteredSfxSpec("Machines/SW_FF_GuildKiln_Idle_Loop.wav", -24.0, True, build_guild_kiln_idle_loop),
    MasteredSfxSpec("Logistics/SW_FF_Catapult_Launch.wav", -15.0, False, build_catapult_launch),
    MasteredSfxSpec("Logistics/SW_FF_Haystack_Land.wav", -15.0, False, build_haystack_land),
    MasteredSfxSpec("Logistics/SW_FF_Belt_WoodRollers_Loop.wav", -27.0, True, build_belt_wood_rollers_loop),
    MasteredSfxSpec("Logistics/SW_FF_Belt_IronRiveted_Loop.wav", -27.0, True, build_belt_iron_riveted_loop),

    # Tier 3-4 Steampunk / Clockwork / Steam
    MasteredSfxSpec("Machines/SW_FF_Foundry_Active_Loop.wav", -20.0, True, build_foundry_active_loop),
    MasteredSfxSpec("Machines/SW_FF_WaterWheel_Active_Loop.wav", -20.0, True, build_waterwheel_active_loop),
    MasteredSfxSpec("Machines/SW_FF_SteamBoiler_Active_Loop.wav", -20.0, True, build_steam_boiler_active_loop),
    MasteredSfxSpec("Machines/SW_FF_SteamBoiler_Idle_Loop.wav", -24.0, True, build_steam_boiler_idle_loop),
    MasteredSfxSpec("Machines/SW_FF_SteamTurbine_Active_Loop.wav", -20.0, True, build_steam_turbine_active_loop),
    MasteredSfxSpec("Machines/SW_FF_Windmill_Masonry_Loop.wav", -24.0, True, build_windmill_masonry_loop),
    MasteredSfxSpec("Machines/SW_FF_ClockworkPump_Active_Loop.wav", -20.0, True, build_clockwork_pump_active_loop),
    MasteredSfxSpec("Machines/SW_FF_ClockworkAssembler_Active_Loop.wav", -20.0, True, build_clockwork_assembler_active_loop),
    MasteredSfxSpec("Machines/SW_FF_DeepDrill_Active_Loop.wav", -20.0, True, build_deep_drill_active_loop),
    MasteredSfxSpec("Machines/SW_FF_AetherCapacitor_Idle_Loop.wav", -24.0, True, build_aether_capacitor_idle_loop),
    MasteredSfxSpec("Logistics/SW_FF_PneumaticTube_Loop.wav", -20.0, True, build_pneumatic_tube_loop),
    MasteredSfxSpec("Logistics/SW_FF_PneumaticIntake_Whoosh.wav", -15.0, False, build_pneumatic_intake_whoosh),
    MasteredSfxSpec("Logistics/SW_FF_Belt_Clockwork_Loop.wav", -27.0, True, build_belt_clockwork_loop),

    # Equipment: Arcane Grimoire & Elemental Spell Orbs
    MasteredSfxSpec("Equipment/SW_FF_Grimoire_Equip.wav", -15.0, False, build_grimoire_equip),
    MasteredSfxSpec("Equipment/SW_FF_Grimoire_Charge.wav", -16.0, False, build_grimoire_charge),
    MasteredSfxSpec("Equipment/SW_FF_Grimoire_Detonate.wav", -14.5, False, build_grimoire_detonate),
    MasteredSfxSpec("Equipment/SW_FF_Spell_Fireball_Cast.wav", -14.5, False, build_spell_fireball_cast),
    MasteredSfxSpec("Equipment/SW_FF_Spell_Venom_Cast.wav", -15.0, False, build_spell_venom_cast),
    MasteredSfxSpec("Equipment/SW_FF_Spell_Tempest_Cast.wav", -14.5, False, build_spell_tempest_cast),
    MasteredSfxSpec("Equipment/SW_FF_Spell_Cluster_Cast.wav", -14.5, False, build_spell_cluster_cast),
    MasteredSfxSpec("Equipment/SW_FF_Spell_Nova_Cast.wav", -14.0, False, build_spell_nova_cast),
    MasteredSfxSpec("Equipment/SW_FF_Spell_Orb_Stick.wav", -15.5, False, build_spell_orb_stick),
    MasteredSfxSpec("Equipment/SW_FF_Spell_Detonate_Elemental.wav", -14.0, False, build_spell_detonate_elemental),
    MasteredSfxSpec("Equipment/SW_FF_Spell_Detonate_Nova.wav", -13.5, False, build_spell_detonate_nova),
)


def verify_sfx(spec: MasteredSfxSpec) -> list[str]:
    errors: list[str] = []
    wav_path = SFX_MASTERED_DIR / spec.rel_out
    if not wav_path.exists():
        return [f"Missing mastered WAV: {spec.rel_out}"]

    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)

    if sr != SR or ch != 1 or sw != 2:
        errors.append(f"{spec.rel_out}: expected 48kHz/1ch/16bit, got {sr}Hz/{ch}ch/{sw*8}bit")

    dur_s = nframes / float(sr)
    if dur_s < 0.25:
        errors.append(f"{spec.rel_out}: duration too short ({dur_s:.3f}s)")
    if spec.is_loop and dur_s < 8.0:
        errors.append(f"{spec.rel_out}: loop shorter than 8.0s ({dur_s:.2f}s)")

    arr = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    pk = float(np.max(np.abs(arr)))
    pk_db = 20.0 * math.log10(pk + 1e-12)
    rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(arr ** 2))) + 1e-12)

    if pk_db > -0.5:
        errors.append(f"{spec.rel_out}: peak {pk_db:.2f} dBFS exceeds -0.5 dBFS ceiling")
    if rms_db < -45.0:
        errors.append(f"{spec.rel_out}: near-silent RMS ({rms_db:.2f} dBFS)")

    if spec.is_loop:
        seam_delta = abs(float(arr[0]) - float(arr[-1]))
        seam_db = 20.0 * math.log10(seam_delta + 1e-12)
        if seam_db > -45.0:
            errors.append(f"{spec.rel_out}: loop wrap seam step {seam_db:.2f} dBFS > -45 dBFS")
        win_n = int(0.10 * sr)
        if arr.size > win_n * 4:
            rms_start = 20.0 * math.log10(float(np.sqrt(np.mean(arr[:win_n] ** 2))) + 1e-12)
            rms_end = 20.0 * math.log10(float(np.sqrt(np.mean(arr[-win_n:] ** 2))) + 1e-12)
            if abs(rms_start - rms_end) > 5.0:
                errors.append(f"{spec.rel_out}: loop RMS wrap jump {abs(rms_start - rms_end):.2f} dB > 5.0 dB")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Build & verify mastered real-world acoustic SFX WAVs.")
    parser.add_argument("--verify", action="store_true", help="Run acoustic QA checks on all generated SFX WAVs.")
    parser.add_argument("--verify-only", action="store_true", help="Only run QA checks without regenerating.")
    parser.add_argument("--filter", type=str, default="", help="Only build specs whose rel_out contains this substring.")
    args = parser.parse_args()

    if not args.verify_only:
        SFX_MASTERED_DIR.mkdir(parents=True, exist_ok=True)
        selected = [s for s in SFX_SPECS if not args.filter or args.filter in s.rel_out]
        for idx, spec in enumerate(selected, start=1):
            samples = spec.builder()
            mastered = _normalize_lufs(samples, spec.target_lufs, spec.is_loop)
            out_path = SFX_MASTERED_DIR / spec.rel_out
            _write_pcm16_wav(out_path, mastered)
            pk_db = 20.0 * math.log10(float(np.max(np.abs(mastered))) + 1e-12)
            dur = mastered.size / float(SR)
            print(f"[{idx:02d}/{len(selected):02d}] {spec.rel_out:42s} dur={dur:5.2f}s  peak={pk_db:6.2f}dBFS")

    if args.verify or args.verify_only:
        all_errors: list[str] = []
        for spec in SFX_SPECS:
            all_errors.extend(verify_sfx(spec))
        if all_errors:
            for err in all_errors:
                print(f"[FAIL] {err}", file=sys.stderr)
            return 1
        print(f"[OK] Verified all {len(SFX_SPECS)} SFX WAVs (48kHz PCM16 mono, peak <= -0.5 dBFS, loop seams < -45 dBFS).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
