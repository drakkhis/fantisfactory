#!/usr/bin/env python3
"""
Synthesize tactile acoustic UI SFX for FantisFactory's Magical Steampunk Wood UI:
  - SW_FF_UI_BrassClick.wav   (crisp brass latch click)
  - SW_FF_UI_WoodThud.wav     (warm mahogany cabinet thud)
  - SW_FF_UI_LeverSnap.wav    (mechanical brass lever snap)
  - SW_FF_UI_ArcaneChime.wav  (soft crystalline rune chime)
  - SW_FF_UI_PageTurn.wav     (vellum parchment rustle)
"""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = REPO_ROOT / "assets" / "audio" / "sfx_mastered" / "UI"
MANIFEST_PATH = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest_ui_sfx.json"
SR = 48000


def _write_wav(path: Path, samples: np.ndarray) -> None:
    peak = float(np.max(np.abs(samples)))
    if peak > 0.0:
        samples = samples / max(peak, 1e-6) * 0.85
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def make_brass_click() -> np.ndarray:
    t = np.linspace(0.0, 0.09, int(SR * 0.09), endpoint=False)
    rng = np.random.default_rng(11)
    tone = (
        0.55 * np.sin(2 * np.pi * 1680 * t) * np.exp(-t * 95)
        + 0.35 * np.sin(2 * np.pi * 3120 * t) * np.exp(-t * 140)
        + 0.25 * rng.normal(0.0, 1.0, len(t)) * np.exp(-t * 220)
    )
    return tone


def make_wood_thud() -> np.ndarray:
    t = np.linspace(0.0, 0.14, int(SR * 0.14), endpoint=False)
    rng = np.random.default_rng(22)
    freq = 145.0 * np.exp(-t * 14.0) + 65.0
    phase = 2 * np.pi * np.cumsum(freq) / SR
    tone = (
        0.75 * np.sin(phase) * np.exp(-t * 36)
        + 0.30 * np.sin(2 * np.pi * 240 * t) * np.exp(-t * 55)
        + 0.18 * rng.normal(0.0, 1.0, len(t)) * np.exp(-t * 120)
    )
    return tone


def make_lever_snap() -> np.ndarray:
    t = np.linspace(0.0, 0.16, int(SR * 0.16), endpoint=False)
    rng = np.random.default_rng(33)
    # Two-stage mechanical latch: wood clack + brass ring
    t2 = np.maximum(0.0, t - 0.032)
    mask2 = (t >= 0.032).astype(np.float32)
    part1 = (0.5 * np.sin(2 * np.pi * 290 * t) + 0.3 * rng.normal(0.0, 1.0, len(t))) * np.exp(-t * 110)
    part2 = mask2 * (0.6 * np.sin(2 * np.pi * 1240 * t2) + 0.35 * np.sin(2 * np.pi * 2410 * t2)) * np.exp(-t2 * 70)
    return part1 + part2


def make_arcane_chime() -> np.ndarray:
    t = np.linspace(0.0, 0.38, int(SR * 0.38), endpoint=False)
    env = (1.0 - np.exp(-t * 180)) * np.exp(-t * 9.5)
    tone = (
        0.55 * np.sin(2 * np.pi * 1046.5 * t)
        + 0.30 * np.sin(2 * np.pi * 1568.0 * t) * np.exp(-t * 4.0)
        + 0.15 * np.sin(2 * np.pi * 2093.0 * t) * np.exp(-t * 7.0)
    ) * env
    return tone


def make_page_turn() -> np.ndarray:
    t = np.linspace(0.0, 0.22, int(SR * 0.22), endpoint=False)
    rng = np.random.default_rng(44)
    white = rng.normal(0.0, 1.0, len(t))
    # Simple 1st-order high-pass + band-shaping for crisp vellum rustle
    hp = np.diff(white, prepend=0.0)
    env = np.sin(np.pi * (t / 0.22)) ** 1.4
    return hp * env * 0.5


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)

    builders = {
        "SW_FF_UI_BrassClick": make_brass_click,
        "SW_FF_UI_WoodThud": make_wood_thud,
        "SW_FF_UI_LeverSnap": make_lever_snap,
        "SW_FF_UI_ArcaneChime": make_arcane_chime,
        "SW_FF_UI_PageTurn": make_page_turn,
    }

    sound_waves = []
    for name, fn in builders.items():
        wav_path = OUT_DIR / f"{name}.wav"
        _write_wav(wav_path, fn())
        sound_waves.append({
            "name": name,
            "dest_folder": "/FantisFactory/Audio/SFX/UI",
            "wav": str(wav_path.relative_to(REPO_ROOT)),
            "looping": False,
            "compression_quality": 65,
            "sound_group": "SOUNDGROUP_EFFECTS",
        })

    MANIFEST_PATH.write_text(json.dumps({"save_dirs": ["/FantisFactory/Audio/SFX/UI"], "sound_waves": sound_waves}, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {len(sound_waves)} UI SFX -> {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
