#!/usr/bin/env python3
"""Procedural fantasy cinematic soundscape bed and voice-ducking mixer for FantisFactory intro."""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np


def _envelope_trapezoid(
    times: np.ndarray,
    start: float,
    attack: float,
    end: float,
    release: float,
) -> np.ndarray:
    """Return a smooth raised-cosine trapezoid envelope in [0, 1]."""
    env = np.zeros_like(times, dtype=np.float32)
    mask = (times >= start) & (times <= end)
    if not np.any(mask):
        return env
    sub = times[mask]
    val = np.ones_like(sub, dtype=np.float32)
    if attack > 0.0:
        a_mask = sub < (start + attack)
        u = np.clip((sub[a_mask] - start) / attack, 0.0, 1.0)
        val[a_mask] = 0.5 - 0.5 * np.cos(np.pi * u)
    if release > 0.0:
        r_mask = sub > (end - release)
        u = np.clip((end - sub[r_mask]) / release, 0.0, 1.0)
        val[r_mask] *= 0.5 - 0.5 * np.cos(np.pi * u)
    env[mask] = val
    return env


def _bandlimited_noise(
    n_samples: int,
    sr: int,
    low_hz: float,
    high_hz: float,
    seed: int,
) -> np.ndarray:
    """Synthesize normalized float32 band-pass filtered Gaussian noise via FFT."""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal(n_samples).astype(np.float32)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n_samples, d=1.0 / sr).astype(np.float32)

    gain = np.ones_like(freqs, dtype=np.float32)
    if low_hz > 0.0:
        trans_lo = max(1.0, low_hz * 0.45)
        gain *= np.clip((freqs - (low_hz - trans_lo)) / (2.0 * trans_lo), 0.0, 1.0)
    if high_hz < sr * 0.5:
        trans_hi = max(10.0, high_hz * 0.35)
        gain *= np.clip(((high_hz + trans_hi) - freqs) / (2.0 * trans_hi), 0.0, 1.0)
    gain[0] = 0.0

    filtered = np.fft.irfft(spec * gain, n=n_samples).astype(np.float32)
    peak = float(np.max(np.abs(filtered))) if n_samples > 0 else 1.0
    if peak > 1e-6:
        filtered /= peak
    return filtered


def _add_bell_chime(
    mix: np.ndarray,
    sr: int,
    t_hit: float,
    freq: float,
    dur: float,
    amp: float,
    partials: Sequence[tuple[float, float]] = ((1.0, 1.0), (2.0, 0.35), (2.98, 0.18)),
) -> None:
    i0 = max(0, int(round(t_hit * sr)))
    i1 = min(len(mix), i0 + int(round(dur * sr)))
    if i1 <= i0:
        return
    t = np.arange(i1 - i0, dtype=np.float32) / sr
    atk = np.minimum(t / 0.008, 1.0)
    sig = np.zeros_like(t, dtype=np.float32)
    for ratio, weight in partials:
        decay = np.exp(-t * (2.8 + ratio * 1.4) / max(dur * 0.5, 0.25))
        sig += np.float32(weight) * np.sin(np.float32(2.0 * math.pi * freq * ratio) * t) * decay
    mix[i0:i1] += np.float32(amp) * atk * sig


def _add_harp_plucks(mix: np.ndarray, sr: int) -> None:
    """Warm D-Dorian arcane harp arpeggio between 19.0s and 59.30s."""
    # D3=146.83, E3=164.81, F3=174.61, A3=220.00, C4=261.63, D4=293.66, E4=329.63, F4=349.23, A4=440.00
    notes = [
        146.83, 220.00, 261.63, 293.66, 329.63, 293.66, 261.63, 220.00,
        174.61, 220.00, 293.66, 349.23, 440.00, 349.23, 293.66, 220.00,
        164.81, 220.00, 261.63, 329.63, 392.00, 329.63, 261.63, 220.00,
        146.83, 220.00, 293.66, 329.63, 440.00, 349.23, 329.63, 220.00,
    ]
    step_sec = 0.42
    t_cursor = 19.4
    idx = 0
    while t_cursor < 59.15:
        freq = notes[idx % len(notes)]
        _add_bell_chime(
            mix,
            sr,
            t_hit=t_cursor,
            freq=freq,
            dur=1.45,
            amp=0.055,
            partials=((1.0, 0.72), (2.0, 0.28), (3.0, 0.10)),
        )
        t_cursor += step_sec
        idx += 1


def render_intro_soundscape(total_samples: int, sr: int = 48000) -> np.ndarray:
    """Synthesize the 48 kHz mono procedural fantasy cinematic SFX & music bed synced to DropPod_Intro_01 t=0."""
    if total_samples <= 0:
        return np.zeros(0, dtype=np.float32)

    times = (np.arange(total_samples, dtype=np.float32) / float(sr))
    mix = np.zeros(total_samples, dtype=np.float32)

    # Precompute three distinct filtered noise beds in one fast pass each
    low_rumble = _bandlimited_noise(total_samples, sr, 24.0, 145.0, seed=101)
    mid_wind = _bandlimited_noise(total_samples, sr, 180.0, 1450.0, seed=202)
    high_air = _bandlimited_noise(total_samples, sr, 1800.0, 6800.0, seed=303)

    # 1. Astral vessel & cabin hum (0.0s -> 66.0s orbital cabin + 66.0s -> 126.5s realmfall + 126.5s -> 139.0s shutdown)
    cabin_env = _envelope_trapezoid(times, 0.0, 0.4, 65.5, 2.0) + 0.55 * _envelope_trapezoid(times, 65.5, 0.5, 138.0, 4.0)
    cabin_hum = (
        0.048 * np.sin(np.float32(2.0 * math.pi * 55.0) * times)
        + 0.032 * np.sin(np.float32(2.0 * math.pi * 82.41) * times)
        + 0.018 * np.sin(np.float32(2.0 * math.pi * 110.0) * times)
    ).astype(np.float32)
    mix += cabin_env * cabin_hum

    # 2. Rune-clamp metallic release + aetheric air vent at convoy separation (1.2s .. 4.2s)
    _add_bell_chime(mix, sr, 1.25, 196.0, 1.35, 0.14, partials=((1.0, 0.8), (2.41, 0.45), (3.87, 0.25)))
    _add_bell_chime(mix, sr, 1.32, 130.81, 1.60, 0.12, partials=((1.0, 0.9), (1.73, 0.35)))
    sep_hiss_env = _envelope_trapezoid(times, 1.30, 0.12, 4.20, 1.50)
    mix += sep_hiss_env * (0.075 * high_air + 0.055 * mid_wind)

    # 3. Scroll unseal telemetry clicks (9.5s -> 16.5s synced to terminal line on cockpit screen)
    for k in range(14):
        t_tick = 9.55 + k * 0.48
        _add_bell_chime(mix, sr, t_tick, 880.0 + (k % 3) * 165.0, 0.14, 0.028, partials=((1.0, 1.0), (2.0, 0.25)))
    _add_bell_chime(mix, sr, 16.35, 587.33, 1.40, 0.085, partials=((1.0, 0.85), (1.5, 0.45), (2.0, 0.3)))

    # 4. Warm D-Dorian bowed pad + harp during briefing (19.0s -> 59.35s, cut sharply during glitch)
    pad_env = _envelope_trapezoid(times, 18.9, 1.3, 59.33, 0.08) + _envelope_trapezoid(times, 61.37, 0.18, 66.2, 2.2)
    pad_chord = (
        0.042 * np.sin(np.float32(2.0 * math.pi * 73.42) * times)    # D2
        + 0.036 * np.sin(np.float32(2.0 * math.pi * 110.0) * times)  # A2
        + 0.028 * np.sin(np.float32(2.0 * math.pi * 146.83) * times) # D3
        + 0.018 * np.sin(np.float32(2.0 * math.pi * 174.61) * times) # F3
    ).astype(np.float32)
    mix += pad_env * pad_chord
    _add_harp_plucks(mix, sr)

    # Ceremonial chime accents at slide changes (20.2s crest, 32.0s vow1, 39.0s vow2, 46.8s vow3, 61.37s recovery)
    for t_slide, freq in ((20.20, 440.0), (32.00, 329.63), (39.00, 349.23), (46.80, 392.00), (61.37, 587.33)):
        _add_bell_chime(mix, sr, t_slide, freq, 1.8, 0.065)

    # 5. Alien Somersloop glitch cue at 59.35s -> 61.35s ("H E A R   O U R   S O N G")
    glitch_pre = _envelope_trapezoid(times, 58.90, 0.10, 59.35, 0.05)
    glitch_main = _envelope_trapezoid(times, 59.35, 0.02, 61.35, 0.06)
    void_carrier = (
        np.sin(np.float32(2.0 * math.pi * 61.74) * times)
        * np.sin(np.float32(2.0 * math.pi * 19.5) * times)
        + 0.65 * np.sin(np.float32(2.0 * math.pi * 311.13) * times)
        + 0.45 * np.sin(np.float32(2.0 * math.pi * 466.16) * times)
    ).astype(np.float32)
    mix += glitch_pre * (0.06 * high_air + 0.05 * void_carrier)
    mix += glitch_main * (0.14 * void_carrier + 0.13 * high_air + 0.11 * low_rumble)

    # 6. Realmfall rumble, atmospheric wind roar & ward-fire crackle (66.0s -> 106.5s)
    fall_rumble_env = _envelope_trapezoid(times, 66.0, 2.5, 126.2, 0.35)
    breach_wind_env = (
        0.55 * _envelope_trapezoid(times, 71.0, 2.0, 99.0, 3.0)
        + 0.85 * _envelope_trapezoid(times, 74.5, 1.2, 86.0, 2.5)
    )
    ward_flame_env = _envelope_trapezoid(times, 79.0, 2.0, 100.0, 2.5)
    mix += fall_rumble_env * (0.15 * low_rumble + 0.03 * cabin_hum)
    mix += breach_wind_env * (0.16 * mid_wind + 0.05 * high_air)
    mix += ward_flame_env * (0.08 * high_air)

    # 7. Dual silk canopy unfurl billows (98.0s, 101.5s) and comical snap (104.5s)
    canopy1_env = _envelope_trapezoid(times, 98.0, 0.18, 101.0, 1.4)
    canopy2_env = _envelope_trapezoid(times, 101.5, 0.16, 104.4, 1.2)
    mix += (canopy1_env + 0.9 * canopy2_env) * (0.19 * mid_wind + 0.09 * high_air)
    snap_env = _envelope_trapezoid(times, 104.45, 0.01, 104.72, 0.15)
    mix += snap_env * (0.16 * high_air + 0.10 * mid_wind)

    # 8. Arresting rune braking hum & rising harmonic pulse (106.5s -> 125.9s)
    brake_env = _envelope_trapezoid(times, 106.5, 1.2, 125.9, 0.12)
    lfo = 0.65 + 0.35 * np.sin(np.float32(2.0 * math.pi * 4.5) * times)
    brake_tone = (
        0.075 * np.sin(np.float32(2.0 * math.pi * 110.0) * times)
        + 0.055 * np.sin(np.float32(2.0 * math.pi * 220.0) * times) * lfo
        + 0.030 * np.sin(np.float32(2.0 * math.pi * 329.63) * times)
    ).astype(np.float32)
    mix += brake_env * (brake_tone + 0.10 * low_rumble + 0.06 * mid_wind)

    # 9. Touchdown heavy sub-bass thump & hull settle creak right at 125.75s -> 128.0s
    i_hit = max(0, int(round(125.75 * sr)))
    i_hit_end = min(total_samples, i_hit + int(round(2.4 * sr)))
    if i_hit_end > i_hit:
        th = np.arange(i_hit_end - i_hit, dtype=np.float32) / sr
        atk = np.minimum(th / 0.012, 1.0)
        freq_sweep = 95.0 * np.exp(-th * 5.2) + 34.0
        phase = np.cumsum(np.float32(2.0 * math.pi) * freq_sweep / float(sr))
        thump = np.float32(0.42) * atk * np.sin(phase) * np.exp(-th * 2.4)
        mix[i_hit:i_hit_end] += thump
    settle_env = _envelope_trapezoid(times, 125.75, 0.05, 128.5, 1.6)
    mix += settle_env * (0.20 * low_rumble + 0.08 * mid_wind)
    _add_bell_chime(mix, sr, 126.40, 146.83, 1.3, 0.07, partials=((1.0, 0.7), (1.42, 0.5), (2.15, 0.3)))

    # 10. Hatch iron latch, vent hiss (139.0s -> 144.2s) & Elderglen valley breeze + arrival chord (143.0s -> end)
    _add_bell_chime(mix, sr, 139.20, 164.81, 0.85, 0.12, partials=((1.0, 0.6), (2.31, 0.55), (3.44, 0.3)))
    _add_bell_chime(mix, sr, 139.65, 220.00, 0.65, 0.09, partials=((1.0, 0.7), (2.75, 0.45)))
    hatch_hiss_env = _envelope_trapezoid(times, 139.3, 0.15, 143.8, 1.8)
    mix += hatch_hiss_env * (0.11 * high_air + 0.07 * mid_wind)

    end_sec = total_samples / float(sr)
    breeze_env = _envelope_trapezoid(times, 142.5, 2.5, end_sec, 1.5)
    mix += breeze_env * (0.042 * mid_wind + 0.018 * high_air)
    _add_bell_chime(mix, sr, 144.20, 293.66, 4.5, 0.045, partials=((1.0, 0.85), (1.5, 0.45), (2.0, 0.25)))
    _add_bell_chime(mix, sr, 144.55, 440.00, 4.2, 0.032, partials=((1.0, 0.85), (2.0, 0.25)))

    return np.clip(mix, -0.75, 0.75).astype(np.float32)


def mix_voice_with_soundscape(
    voice: np.ndarray,
    bed: np.ndarray,
    sr: int = 48000,
    duck_db: float = -10.0,
) -> np.ndarray:
    """Sidechain-duck soundscape bed beneath Master Aldric speech and soft-limit safely below 0.985."""
    n = min(len(voice), len(bed))
    v = voice[:n].astype(np.float32, copy=False)
    b = bed[:n].astype(np.float32, copy=False)

    # Frame-rate speech RMS envelope at 10ms resolution (fast vectorized downsample)
    hop = max(1, int(round(0.010 * sr)))
    n_frames = max(1, (n + hop - 1) // hop)
    padded_len = n_frames * hop
    v_pad = np.zeros(padded_len, dtype=np.float32)
    v_pad[:n] = v
    frame_rms = np.sqrt(np.mean(v_pad.reshape(n_frames, hop) ** 2, axis=1) + 1e-12)

    # Smooth envelope with 40ms attack / 260ms release (~16k iterations -> ~3ms)
    atk_coef = 1.0 - math.exp(-0.010 / 0.040)
    rel_coef = 1.0 - math.exp(-0.010 / 0.260)
    env_frames = np.zeros(n_frames, dtype=np.float32)
    cur = 0.0
    for idx in range(n_frames):
        target = float(frame_rms[idx])
        coef = atk_coef if target > cur else rel_coef
        cur += coef * (target - cur)
        env_frames[idx] = cur

    frame_centers = (np.arange(n_frames, dtype=np.float32) + 0.5) * float(hop)
    sample_idx = np.arange(n, dtype=np.float32)
    speech_env = np.interp(sample_idx, frame_centers, env_frames).astype(np.float32)

    # Map speech envelope (threshold ~0.018) to duck multiplier in [min_duck, 1.0]
    min_duck = float(10.0 ** (duck_db / 20.0))
    speech_activity = np.clip((speech_env - 0.012) / 0.045, 0.0, 1.0)
    duck_gain = np.float32(1.0) - np.float32(1.0 - min_duck) * speech_activity

    summed = v + b * duck_gain
    # Gentle transparent soft-knee limiter above 0.90 so peaks stay strictly under 0.985
    peak = float(np.max(np.abs(summed))) if n > 0 else 0.0
    if peak > 0.94:
        summed = np.float32(0.98) * np.tanh(summed / np.float32(0.98))
    return np.clip(summed, -0.985, 0.985).astype(np.float32)
