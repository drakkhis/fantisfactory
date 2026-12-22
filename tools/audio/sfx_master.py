#!/usr/bin/env python3
"""Pro Game-Audio Mastering, Multi-Layer Mixer, Telemetry Audit & HTML Audition Generator.

Designed for Satisfactory / UE5 (48 kHz 16-bit PCM mono for 3D SFX, stereo optional),
replacing quiet broadcast -16 LUFS normalization with punchy, mix-ready game audio profiles:

  - hero_oneshot  : -10.5 LUFS, -0.8 dBFS true peak (Roars, Fireballs, Explosions, Boss Hits)
  - combat_foley  : -12.0 LUFS, -0.8 dBFS true peak (Stomps, Axe Chops/Swings, Melee, Reloads)
  - machine_active: -16.0 LUFS, -1.0 dBFS peak (Active factory/forge loops)
  - ambient_loop  : -21.0 LUFS, -1.2 dBFS peak (Idle / belt / environmental loops)
  - raw_loud      : -11.0 LUFS, -0.8 dBFS true peak (Clean loudness lift without heavy EQ)
"""

from __future__ import annotations

import argparse
import dataclasses
import html
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

SR_DEFAULT = 48000


@dataclasses.dataclass(frozen=True)
class MasterProfile:
    name: str
    target_lufs: float
    target_rms_fallback: float  # used when clip < 0.45s (too short for EBU R128 gating)
    ceiling_dbfs: float
    highpass_hz: float
    lowpass_hz: float
    low_shelf_hz: float
    low_shelf_db: float
    presence_hz: float
    presence_db: float
    presence_q: float
    comp_threshold_db: float
    comp_ratio: float
    comp_attack_ms: float
    comp_release_ms: float
    drive: float  # soft-saturation drive (1.0 = bypass, 1.3-1.8 = warm punch)
    trim_silence: bool
    min_duration_s: float
    is_loop: bool


PROFILES: dict[str, MasterProfile] = {
    "hero_oneshot": MasterProfile(
        name="hero_oneshot",
        target_lufs=-12.5,
        target_rms_fallback=-13.0,
        ceiling_dbfs=-1.2,
        highpass_hz=35.0,
        lowpass_hz=17500.0,
        low_shelf_hz=90.0,
        low_shelf_db=1.8,
        presence_hz=3000.0,
        presence_db=1.8,
        presence_q=0.9,
        comp_threshold_db=-18.0,
        comp_ratio=2.2,
        comp_attack_ms=10.0,
        comp_release_ms=100.0,
        drive=1.12,
        trim_silence=True,
        min_duration_s=0.45,
        is_loop=False,
    ),
    "combat_foley": MasterProfile(
        name="combat_foley",
        target_lufs=-13.5,
        target_rms_fallback=-13.5,
        ceiling_dbfs=-1.2,
        highpass_hz=38.0,
        lowpass_hz=18000.0,
        low_shelf_hz=85.0,
        low_shelf_db=1.4,
        presence_hz=3500.0,
        presence_db=1.5,
        presence_q=1.0,
        comp_threshold_db=-17.0,
        comp_ratio=2.0,
        comp_attack_ms=16.0,  # preserve sharp transient crack
        comp_release_ms=80.0,
        drive=1.08,
        trim_silence=True,
        min_duration_s=0.35,
        is_loop=False,
    ),
    "machine_active": MasterProfile(
        name="machine_active",
        target_lufs=-16.0,
        target_rms_fallback=-16.0,
        ceiling_dbfs=-1.0,
        highpass_hz=45.0,
        lowpass_hz=16000.0,
        low_shelf_hz=110.0,
        low_shelf_db=1.0,
        presence_hz=2600.0,
        presence_db=1.2,
        presence_q=0.8,
        comp_threshold_db=-20.0,
        comp_ratio=2.2,
        comp_attack_ms=15.0,
        comp_release_ms=120.0,
        drive=1.15,
        trim_silence=False,
        min_duration_s=1.0,
        is_loop=True,
    ),
    "ambient_loop": MasterProfile(
        name="ambient_loop",
        target_lufs=-21.0,
        target_rms_fallback=-21.0,
        ceiling_dbfs=-1.5,
        highpass_hz=45.0,
        lowpass_hz=15000.0,
        low_shelf_hz=100.0,
        low_shelf_db=0.0,
        presence_hz=2500.0,
        presence_db=0.0,
        presence_q=0.8,
        comp_threshold_db=-24.0,
        comp_ratio=1.8,
        comp_attack_ms=25.0,
        comp_release_ms=180.0,
        drive=1.0,
        trim_silence=False,
        min_duration_s=1.0,
        is_loop=True,
    ),
    "raw_loud": MasterProfile(
        name="raw_loud",
        target_lufs=-11.0,
        target_rms_fallback=-11.5,
        ceiling_dbfs=-0.8,
        highpass_hz=32.0,
        lowpass_hz=18500.0,
        low_shelf_hz=90.0,
        low_shelf_db=0.5,
        presence_hz=3000.0,
        presence_db=0.8,
        presence_q=0.9,
        comp_threshold_db=-16.0,
        comp_ratio=2.2,
        comp_attack_ms=12.0,
        comp_release_ms=80.0,
        drive=1.20,
        trim_silence=True,
        min_duration_s=0.25,
        is_loop=False,
    ),
}


def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def lin_to_db(val: float) -> float:
    return 20.0 * math.log10(max(val, 1e-12))


def decode_audio(
    path: Path,
    sr: int = SR_DEFAULT,
    channels: int = 1,
    filters: str | None = None,
) -> np.ndarray:
    """Decode any audio file via ffmpeg to float32 numpy array shape (N,) if mono else (N, C)."""
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(path),
    ]
    if filters:
        cmd += ["-af", filters]
    cmd += [
        "-ar",
        str(sr),
        "-ac",
        str(channels),
        "-f",
        "f32le",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    arr = np.frombuffer(proc.stdout, dtype=np.float32).copy()
    if channels > 1:
        arr = arr.reshape(-1, channels)
    return arr


def write_wav_pcm16(path: Path, samples: np.ndarray, sr: int = SR_DEFAULT) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(samples, dtype=np.float64)
    if arr.ndim == 1:
        ch = 1
    else:
        ch = arr.shape[1]
    clipped = np.clip(arr, -1.0, 1.0)
    pcm = np.round(clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def apply_ffmpeg_filter(samples: np.ndarray, af: str, sr: int = SR_DEFAULT) -> np.ndarray:
    """Run an ffmpeg audio filter chain over float32 audio via stdin/stdout pipes."""
    arr = np.asarray(samples, dtype=np.float32)
    ch = 1 if arr.ndim == 1 else arr.shape[1]
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "f32le",
        "-ar",
        str(sr),
        "-ac",
        str(ch),
        "-i",
        "pipe:0",
        "-af",
        af,
        "-ar",
        str(sr),
        "-ac",
        str(ch),
        "-f",
        "f32le",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, input=arr.tobytes(), capture_output=True, check=True)
    out = np.frombuffer(proc.stdout, dtype=np.float32).copy()
    if ch > 1:
        out = out.reshape(-1, ch)
    return out


def measure_lufs(samples: np.ndarray, sr: int = SR_DEFAULT) -> float | None:
    arr = np.asarray(samples, dtype=np.float32)
    ch = 1 if arr.ndim == 1 else arr.shape[1]
    proc = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-f",
            "f32le",
            "-ar",
            str(sr),
            "-ac",
            str(ch),
            "-i",
            "pipe:0",
            "-af",
            "ebur128=framelog=quiet",
            "-f",
            "null",
            "-",
        ],
        input=arr.tobytes(),
        capture_output=True,
        check=True,
    )
    stderr = proc.stderr.decode("utf-8", errors="replace")
    matches = re.findall(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", stderr)
    if not matches:
        return None
    val = float(matches[-1])
    return None if val <= -68.0 else val


def analyze_wav(path: Path) -> dict[str, Any]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        n = wf.getnframes()
        sw = wf.getsampwidth()
        raw = wf.readframes(n)
    dtype = np.int16 if sw == 2 else np.int32
    scale = 32768.0 if sw == 2 else 2147483648.0
    arr = np.frombuffer(raw, dtype=dtype).astype(np.float32) / scale
    if ch > 1:
        arr = arr.reshape(-1, ch)
    dur = n / float(sr) if sr > 0 else 0.0
    peak = float(np.max(np.abs(arr))) if arr.size else 0.0
    rms = float(np.sqrt(np.mean(arr**2))) if arr.size else 0.0
    # Active RMS (samples above -35 dB relative to peak)
    mono = arr if arr.ndim == 1 else np.mean(arr, axis=1)
    thresh = max(peak * db_to_lin(-30.0), 1e-5)
    active = mono[np.abs(mono) >= thresh]
    active_rms = float(np.sqrt(np.mean(active**2))) if active.size > 0 else rms
    lufs = measure_lufs(arr, sr=sr) if arr.size > 0 else None
    return {
        "file": str(path),
        "name": path.name,
        "sr": sr,
        "channels": ch,
        "duration_s": round(dur, 3),
        "lufs": round(lufs, 2) if lufs is not None else None,
        "rms_dbfs": round(lin_to_db(rms), 2),
        "active_rms_dbfs": round(lin_to_db(active_rms), 2),
        "peak_dbfs": round(lin_to_db(peak), 2),
        "crest_db": round(lin_to_db(peak) - lin_to_db(active_rms), 2),
    }


def smart_trim(
    samples: np.ndarray,
    sr: int,
    lead_thresh_db: float = -38.0,
    tail_thresh_db: float = -46.0,
    lead_pad_ms: float = 12.0,
    tail_pad_ms: float = 120.0,
    min_duration_s: float = 0.35,
    max_duration_s: float = 0.0,
) -> np.ndarray:
    """Envelope-aware silence trim that preserves punchy attacks AND natural low-end decay tails."""
    arr = np.asarray(samples, dtype=np.float32)
    mono = np.abs(arr if arr.ndim == 1 else np.max(np.abs(arr), axis=1))
    peak = float(np.max(mono)) if mono.size else 0.0
    if peak < 1e-6:
        return arr

    # 10ms RMS envelope for stable detection without cutting subtle low-frequency tails
    win = max(1, int(sr * 0.010))
    kernel = np.ones(win, dtype=np.float32) / float(win)
    env = np.sqrt(np.convolve(mono**2, kernel, mode="same") + 1e-12)
    env_peak = float(np.max(env))

    lead_thr = env_peak * db_to_lin(lead_thresh_db)
    tail_thr = env_peak * db_to_lin(tail_thresh_db)

    above_lead = np.flatnonzero(env >= lead_thr)
    above_tail = np.flatnonzero(env >= tail_thr)
    if above_lead.size == 0 or above_tail.size == 0:
        return arr

    start = max(0, int(above_lead[0]) - int(sr * lead_pad_ms / 1000.0))
    end = min(len(mono), int(above_tail[-1]) + int(sr * tail_pad_ms / 1000.0))

    min_samples = int(sr * min_duration_s)
    if (end - start) < min_samples:
        end = min(len(mono), start + min_samples)
    if max_duration_s > 0.0:
        max_samples = int(sr * max_duration_s)
        if (end - start) > max_samples:
            end = start + max_samples

    trimmed = arr[start:end].copy()
    # Micro fade-in (4ms) & smooth fade-out (35ms) to prevent clicks
    fi = min(int(sr * 0.004), len(trimmed) // 4)
    fo = min(int(sr * 0.035), len(trimmed) // 3)
    if fi > 1:
        ramp = np.linspace(0.0, 1.0, fi, dtype=np.float32)
        if trimmed.ndim > 1:
            ramp = ramp[:, None]
        trimmed[:fi] *= ramp
    if fo > 1:
        ramp = np.linspace(1.0, 0.0, fo, dtype=np.float32)
        if trimmed.ndim > 1:
            ramp = ramp[:, None]
        trimmed[-fo:] *= ramp
    return trimmed


def soft_saturate(samples: np.ndarray, drive: float) -> np.ndarray:
    """Warm analog-style harmonic saturation (adds perceived loudness & bite without harsh clipping)."""
    if drive <= 1.001:
        return samples
    arr = np.asarray(samples, dtype=np.float64)
    peak_before = float(np.max(np.abs(arr))) + 1e-9
    norm = arr / peak_before
    sat = np.tanh(norm * drive) / math.tanh(drive)
    return (sat * peak_before).astype(np.float32)


def make_seamless_loop(samples: np.ndarray, sr: int, xfade_s: float = 0.8) -> np.ndarray:
    arr = np.asarray(samples, dtype=np.float32)
    xf = int(sr * xfade_s)
    if len(arr) <= xf * 2 + 100:
        return arr
    body = arr[:-xf].copy()
    tail = arr[-xf:]
    t = np.linspace(0.0, math.pi * 0.5, xf, dtype=np.float32)
    fade_in = np.sin(t)
    fade_out = np.cos(t)
    if arr.ndim > 1:
        fade_in = fade_in[:, None]
        fade_out = fade_out[:, None]
    body[:xf] = body[:xf] * fade_in + tail * fade_out
    return body


def master_audio(
    samples: np.ndarray,
    profile: MasterProfile,
    sr: int = SR_DEFAULT,
    max_duration_s: float = 0.0,
) -> np.ndarray:
    """Apply full game-audio mastering chain: DC/EQ -> Compressor -> Saturation -> Loudness -> Brickwall Limiter."""
    arr = np.asarray(samples, dtype=np.float32)
    arr = arr - np.mean(arr, axis=0, keepdims=True)

    # 1. Trim silence BEFORE loudness measurement so leading/trailing air never skews LUFS
    if profile.trim_silence:
        arr = smart_trim(
            arr,
            sr=sr,
            min_duration_s=profile.min_duration_s,
            max_duration_s=max_duration_s,
        )

    # 2. Pre-normalize to -3 dBFS peak so EQ & compressor thresholds behave consistently
    pk = float(np.max(np.abs(arr)))
    if pk > 1e-6:
        arr = arr * (db_to_lin(-3.0) / pk)

    # 3. Sculptural EQ + bus compression via ffmpeg
    filters = [
        f"highpass=f={profile.highpass_hz:.1f}:p=2",
        f"lowpass=f={profile.lowpass_hz:.1f}:p=2",
    ]
    if abs(profile.low_shelf_db) > 0.05:
        filters.append(f"bass=f={profile.low_shelf_hz:.1f}:g={profile.low_shelf_db:.2f}:w=0.8")
    if abs(profile.presence_db) > 0.05:
        filters.append(
            f"equalizer=f={profile.presence_hz:.1f}:t=q:w={profile.presence_q:.2f}:g={profile.presence_db:.2f}"
        )
    thr_lin = db_to_lin(profile.comp_threshold_db)
    filters.append(
        f"acompressor=threshold={thr_lin:.6f}:ratio={profile.comp_ratio:.2f}:"
        f"attack={profile.comp_attack_ms:.1f}:release={profile.comp_release_ms:.1f}:knee=4:makeup=1.5"
    )
    arr = apply_ffmpeg_filter(arr, ",".join(filters), sr=sr)

    # 4. Warm harmonic saturation for density & perceived loudness
    arr = soft_saturate(arr, profile.drive)

    # 5. Seamless loop crossfade if loop profile
    if profile.is_loop:
        arr = make_seamless_loop(arr, sr=sr, xfade_s=0.85)

    # 6. Loudness calibration to target LUFS (or active RMS fallback on very short hits)
    cur_lufs = measure_lufs(arr, sr=sr)
    if cur_lufs is not None and (len(arr) / float(sr)) >= 0.55:
        gain_db = profile.target_lufs - cur_lufs
    else:
        mono = arr if arr.ndim == 1 else np.mean(arr, axis=1)
        pk_now = float(np.max(np.abs(mono))) + 1e-9
        active = mono[np.abs(mono) >= pk_now * db_to_lin(-28.0)]
        cur_rms_db = lin_to_db(float(np.sqrt(np.mean(active**2)))) if active.size else -30.0
        gain_db = profile.target_rms_fallback - cur_rms_db

    # Cap extreme gain boosts on nearly-silent inputs
    gain_db = max(-18.0, min(26.0, gain_db))
    arr = arr * db_to_lin(gain_db)

    # 7. True-peak brickwall limiter via ffmpeg alimiter (smooth, zero hard digital clipping)
    ceil_lin = db_to_lin(profile.ceiling_dbfs)
    arr = apply_ffmpeg_filter(
        arr,
        f"alimiter=limit={ceil_lin:.6f}:attack=3:release=45:level=false:asc=true",
        sr=sr,
    )

    # 8. Final safety ceiling clamp only (never pull up past target LUFS into distortion)
    pk_final = float(np.max(np.abs(arr)))
    if pk_final > ceil_lin:
        arr *= (ceil_lin * 0.992) / pk_final

    # Second LUFS verification pass: if limiter/saturation pushed integrated loudness > target+0.8 LUFS, trim cleanly
    final_lufs = measure_lufs(arr, sr=sr)
    if final_lufs is not None and final_lufs > (profile.target_lufs + 0.8):
        arr = arr * db_to_lin(profile.target_lufs - final_lufs)

    return arr.astype(np.float32)


def synth_sub_thump(
    duration_s: float = 0.55,
    start_hz: float = 82.0,
    end_hz: float = 30.0,
    sr: int = SR_DEFAULT,
    punch_click: bool = True,
) -> np.ndarray:
    """Synthesize a clean, cinematic sub-bass impact drop for giant stomps, slams, and roars."""
    n = int(sr * duration_s)
    t = np.arange(n, dtype=np.float64) / float(sr)
    # Exponential frequency sweep from start_hz down to end_hz
    tau = max(0.06, duration_s * 0.28)
    freqs = end_hz + (start_hz - end_hz) * np.exp(-t / tau)
    phase = 2.0 * math.pi * np.cumsum(freqs) / float(sr)
    body = np.sin(phase) + 0.28 * np.sin(2.0 * phase)
    # Fast attack (4ms), deep resonant decay
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / (duration_s * 0.34))
    out = body * env
    if punch_click:
        # Subtle low-mid thud transient at 0..25ms
        rng = np.random.default_rng(42)
        noise = rng.standard_normal(n) * np.exp(-t / 0.014)
        out += 0.25 * noise
    pk = float(np.max(np.abs(out))) + 1e-9
    return (out / pk * 0.85).astype(np.float32)


def render_layer(spec: dict[str, Any], base_dir: Path, sr: int = SR_DEFAULT) -> np.ndarray:
    """Load/synthesize a single layer with optional pitch shift (semitones), EQ, and gain."""
    if spec.get("synth") == "sub_thump":
        arr = synth_sub_thump(
            duration_s=float(spec.get("duration_s", 0.55)),
            start_hz=float(spec.get("start_hz", 82.0)),
            end_hz=float(spec.get("end_hz", 30.0)),
            sr=sr,
            punch_click=bool(spec.get("punch_click", True)),
        )
    else:
        src = Path(spec["file"])
        if not src.is_absolute():
            src = (base_dir / src).resolve()
        filters: list[str] = []
        trim_start = float(spec.get("trim_start_s", 0.0))
        trim_end = float(spec.get("trim_end_s", 0.0))
        if trim_start > 0.0 or trim_end > 0.0:
            t_args = f"start={trim_start:.4f}"
            if trim_end > 0.0:
                t_args += f":end={trim_end:.4f}"
            filters.append(f"atrim={t_args},asetpts=PTS-STARTPTS")
        semitones = float(spec.get("semitones", 0.0))
        if abs(semitones) > 0.01:
            # Pure speed+pitch shift (organic creature pitching — lowers both pitch & formants!)
            ratio = 2.0 ** (semitones / 12.0)
            filters.append(f"asetrate={int(round(sr * ratio))},aresample={sr}")
        hp = float(spec.get("highpass_hz", 0.0))
        lp = float(spec.get("lowpass_hz", 0.0))
        if hp > 0.0:
            filters.append(f"highpass=f={hp:.1f}:p=2")
        if lp > 0.0:
            filters.append(f"lowpass=f={lp:.1f}:p=2")
        arr = decode_audio(src, sr=sr, channels=1, filters=",".join(filters) if filters else None)
        # Normalize each layer to -6 dBFS peak before applying relative mix gain_db
        pk = float(np.max(np.abs(arr)))
        if pk > 1e-6:
            arr = arr * (db_to_lin(-6.0) / pk)

    gain_db = float(spec.get("gain_db", 0.0))
    return (arr * db_to_lin(gain_db)).astype(np.float32)


def mix_recipe(recipe: dict[str, Any], base_dir: Path, out_path: Path, sr: int = SR_DEFAULT) -> dict[str, Any]:
    layers_rendered: list[tuple[int, np.ndarray]] = []
    max_len = 0
    for layer_spec in recipe["layers"]:
        offset_s = float(layer_spec.get("offset_s", 0.0))
        offset_samp = max(0, int(round(offset_s * sr)))
        wav = render_layer(layer_spec, base_dir=base_dir, sr=sr)
        layers_rendered.append((offset_samp, wav))
        max_len = max(max_len, offset_samp + len(wav))

    mix = np.zeros(max_len, dtype=np.float64)
    for offset_samp, wav in layers_rendered:
        mix[offset_samp : offset_samp + len(wav)] += wav

    profile_name = str(recipe.get("profile", "hero_oneshot"))
    profile = PROFILES[profile_name]
    max_dur = float(recipe.get("max_duration_s", 0.0))
    mastered = master_audio(mix.astype(np.float32), profile=profile, sr=sr, max_duration_s=max_dur)
    write_wav_pcm16(out_path, mastered, sr=sr)
    return analyze_wav(out_path)


def build_audition_html(audition_dir: Path, title: str, groups: list[dict[str, Any]]) -> Path:
    """Create a dark-mode interactive A/B comparison HTML page with audio players & LUFS telemetry."""
    out_html = audition_dir / "audition.html"
    rows_html: list[str] = []
    for grp in groups:
        cards: list[str] = []
        for item in grp["items"]:
            wav_path = Path(item["path"])
            stats = analyze_wav(wav_path) if wav_path.exists() else {}
            rel = os.path.relpath(wav_path, audition_dir)
            lufs_str = f"{stats.get('lufs')} LUFS" if stats.get("lufs") is not None else f"{stats.get('active_rms_dbfs')} dBFS RMS"
            badge_cls = "badge-old" if item.get("tag") == "OLD" else ("badge-layer" if "LAYER" in str(item.get("tag", "")) else "badge-new")
            cards.append(
                f"""
                <div class="card">
                  <div class="card-head">
                    <span class="badge {badge_cls}">{html.escape(str(item.get('tag', 'TAKE')))}</span>
                    <strong>{html.escape(str(item['label']))}</strong>
                  </div>
                  <audio controls preload="metadata" src="{html.escape(rel)}"></audio>
                  <div class="meta">
                    <span>{stats.get('duration_s', '?')}s</span>
                    <span>{lufs_str}</span>
                    <span>Peak {stats.get('peak_dbfs', '?')} dBFS</span>
                    <span>{stats.get('sr', '?')} Hz</span>
                  </div>
                  <div class="notes">{html.escape(str(item.get('notes', '')))}</div>
                </div>"""
            )
        rows_html.append(
            f"""
            <section class="group">
              <h2>{html.escape(str(grp['title']))}</h2>
              <div class="grid">{''.join(cards)}</div>
            </section>"""
        )

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{html.escape(title)}</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; background: #12151c; color: #e8edf5; margin: 0; padding: 24px 32px; }}
  h1 {{ margin: 0 0 8px 0; font-size: 24px; }}
  p.sub {{ color: #9aa6bc; margin: 0 0 24px 0; }}
  .group {{ margin-bottom: 30px; border-top: 1px solid #262c3a; padding-top: 18px; }}
  .group h2 {{ margin: 0 0 14px 0; font-size: 18px; color: #ffd089; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 14px; }}
  .card {{ background: #1b202b; border: 1px solid #2c3446; border-radius: 10px; padding: 14px; }}
  .card-head {{ display: flex; align-items: center; gap: 8px; margin-bottom: 10px; font-size: 14px; }}
  audio {{ width: 100%; height: 36px; margin-bottom: 8px; }}
  .meta {{ display: flex; flex-wrap: wrap; gap: 10px; font-size: 12px; color: #9fb0cc; font-family: ui-monospace, monospace; }}
  .notes {{ font-size: 12px; color: #7e8aa1; margin-top: 6px; }}
  .badge {{ font-size: 11px; font-weight: 700; padding: 2px 7px; border-radius: 999px; letter-spacing: 0.4px; }}
  .badge-old {{ background: #4a2a2a; color: #ffb3b3; }}
  .badge-new {{ background: #1f4538; color: #8ff0c8; }}
  .badge-layer {{ background: #4a3a18; color: #ffe08a; }}
</style>
</head>
<body>
  <h1>{html.escape(title)}</h1>
  <p class="sub">Click play to compare Old (Stable Audio Open -16 LUFS) vs. MOSS-SoundEffect-v2.0 (48 kHz) vs. TangoFlux vs. Multi-Layer Mastered (-10.5 to -12 LUFS, -0.8 dBFS peak).</p>
  {''.join(rows_html)}
</body>
</html>
"""
    out_html.write_text(doc, encoding="utf-8")
    return out_html


def main() -> int:
    parser = argparse.ArgumentParser(description="Game-Audio SFX Masterer, Multi-Layer Mixer & Auditor")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_master = sub.add_parser("master", help="Master one WAV file with a game-audio profile")
    p_master.add_argument("--in", dest="inp", required=True)
    p_master.add_argument("--out", required=True)
    p_master.add_argument("--profile", choices=sorted(PROFILES.keys()), default="hero_oneshot")
    p_master.add_argument("--channels", type=int, default=1)
    p_master.add_argument("--sr", type=int, default=SR_DEFAULT)
    p_master.add_argument("--max-dur", type=float, default=0.0)

    p_mix = sub.add_parser("mix", help="Render & master a multi-layer JSON recipe")
    p_mix.add_argument("--recipe", required=True)
    p_mix.add_argument("--out", required=True)

    p_audit = sub.add_parser("audit", help="Audit loudness/peaks/durations of WAV files")
    p_audit.add_argument("paths", nargs="+")

    args = parser.parse_args()

    if args.cmd == "master":
        src = Path(args.inp)
        dst = Path(args.out)
        arr = decode_audio(src, sr=args.sr, channels=args.channels)
        out = master_audio(arr, profile=PROFILES[args.profile], sr=args.sr, max_duration_s=args.max_dur)
        write_wav_pcm16(dst, out, sr=args.sr)
        stats = analyze_wav(dst)
        print(json.dumps(stats))
        return 0

    if args.cmd == "mix":
        rec_path = Path(args.recipe).resolve()
        recipe = json.loads(rec_path.read_text(encoding="utf-8"))
        stats = mix_recipe(recipe, base_dir=rec_path.parent, out_path=Path(args.out))
        print(json.dumps(stats))
        return 0

    if args.cmd == "audit":
        files: list[Path] = []
        for p in args.paths:
            pp = Path(p)
            if pp.is_dir():
                files.extend(sorted(pp.rglob("*.wav")))
            elif pp.exists():
                files.append(pp)
        quiet_flags = 0
        for f in files:
            s = analyze_wav(f)
            flag = ""
            if s["peak_dbfs"] < -3.0 or (s["lufs"] is not None and s["lufs"] < -19.0):
                flag = "  <-- QUIET"
                quiet_flags += 1
            lufs_s = f"{s['lufs']:6.1f} LUFS" if s["lufs"] is not None else "   N/A LUFS"
            print(
                f"{s['name']:36s} {s['sr']}Hz {s['channels']}ch {s['duration_s']:5.2f}s  "
                f"{lufs_s}  RMS={s['rms_dbfs']:6.1f}  Peak={s['peak_dbfs']:5.1f} dBFS{flag}"
            )
        print(f"Audited {len(files)} file(s); quiet/under-peaked warnings: {quiet_flags}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
