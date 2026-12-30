#!/usr/bin/env python3
"""Generate and multi-layer master the 4 colossal Eldritch Sky SFX via Local SFX Studio (MOSS v2.0) + sfx_master.py.

Outputs (48 kHz mono 16-bit PCM WAV):
  assets/audio/sfx_mastered/Creatures/SW_FF_Eldritch_Emerge.wav
  assets/audio/sfx_mastered/Creatures/SW_FF_Eldritch_PresenceLoop.wav
  assets/audio/sfx_mastered/Creatures/SW_FF_Eldritch_Depart.wav
  assets/audio/sfx_mastered/Creatures/SW_FF_Eldritch_DistantCall.wav
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SFX_STUDIO = Path("/mnt/Workspace/AI/sfx-studio/sfx_studio.py")
RAW_DIR = REPO_ROOT / "assets" / "audio" / "sfx_raw" / "eldritch_horror"
OUT_DIR = REPO_ROOT / "assets" / "audio" / "sfx_mastered" / "Creatures"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sfx_master  # noqa: E402


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    jobs = [
        {
            "prompt": (
                "Colossal dimensional portal tearing open in the sky, massive cracking stone and brass arch "
                "groaning under immense claws, wet eldritch abyssal growl and seismic sub-bass tremor, dry cinematic sound effect, no music"
            ),
            "duration": 9.0,
            "steps": 60,
            "cfg_scale": 4.5,
            "variants": 1,
            "seed": 5101,
            "out": str(RAW_DIR / "eldritch_emerge_body.wav"),
        },
        {
            "prompt": (
                "Deep ominous abyssal void rumble drone, slow pulsing sub-bass cosmic pressure and faint eerie "
                "crystalline shimmer hum in the distant sky, continuous seamless atmosphere, no melody, no drums"
            ),
            "duration": 12.0,
            "steps": 55,
            "cfg_scale": 4.2,
            "variants": 1,
            "seed": 5102,
            "out": str(RAW_DIR / "eldritch_presence_drone.wav"),
        },
        {
            "prompt": (
                "Enormous colossal leviathan unfurling massive leathery cosmic wings with thunderous deep air pressure "
                "whoosh and resonant abyssal horn roar receding into the high clouds, cinematic creature flight sound effect, no music"
            ),
            "duration": 8.5,
            "steps": 60,
            "cfg_scale": 4.5,
            "variants": 1,
            "seed": 5103,
            "out": str(RAW_DIR / "eldritch_depart_body.wav"),
        },
        {
            "prompt": (
                "Distant haunting deep whale-like eldritch sky leviathan vocalization echoing faintly across high "
                "mountain clouds and open ocean, eerie hollow low-frequency call fading softly, no music"
            ),
            "duration": 5.5,
            "steps": 55,
            "cfg_scale": 4.2,
            "variants": 1,
            "seed": 5104,
            "out": str(RAW_DIR / "eldritch_distant_call.wav"),
        },
    ]

    jobs_path = RAW_DIR / "moss_jobs.json"
    jobs_path.write_text(json.dumps(jobs, indent=2), encoding="utf-8")

    # Skip MOSS generation only if all 4 raw WAVs already exist
    raw_files = [Path(j["out"]) for j in jobs]
    if not all(p.is_file() and p.stat().st_size > 1000 for p in raw_files):
        cmd = [
            "python3",
            str(SFX_STUDIO),
            "--engine",
            "moss",
            "--batch",
            str(jobs_path),
        ]
        print(f"[CMD] {' '.join(cmd)}", flush=True)
        subprocess.run(cmd, check=True)
    else:
        print("[EldritchSFX] Reusing existing MOSS v2.0 raw takes.", flush=True)

    # Multi-layer mastering via sfx_master.py
    recipes = [
        (
            "SW_FF_Eldritch_Emerge.wav",
            {
                "profile": "hero_oneshot",
                "max_duration_s": 9.2,
                "layers": [
                    {"file": "eldritch_emerge_body.wav", "highpass_hz": 55.0, "gain_db": 0.0, "offset_s": 0.0},
                    {"file": "eldritch_emerge_body.wav", "pitch_semitones": -4.0, "lowpass_hz": 420.0, "gain_db": -2.5, "offset_s": 0.06},
                    {"synth": "sub_thump", "start_hz": 82.0, "end_hz": 28.0, "duration_s": 1.35, "gain_db": -2.5, "offset_s": 0.05},
                    {"synth": "sub_thump", "start_hz": 68.0, "end_hz": 26.0, "duration_s": 1.15, "gain_db": -4.0, "offset_s": 2.40},
                ],
            },
        ),
        (
            "SW_FF_Eldritch_PresenceLoop.wav",
            {
                "profile": "ambient_loop",
                "max_duration_s": 11.5,
                "layers": [
                    {"file": "eldritch_presence_drone.wav", "highpass_hz": 38.0, "lowpass_hz": 2600.0, "gain_db": 0.0, "offset_s": 0.0},
                    {"file": "eldritch_presence_drone.wav", "pitch_semitones": -5.0, "lowpass_hz": 280.0, "gain_db": -3.5, "offset_s": 0.0},
                ],
            },
        ),
        (
            "SW_FF_Eldritch_Depart.wav",
            {
                "profile": "hero_oneshot",
                "max_duration_s": 8.6,
                "layers": [
                    {"file": "eldritch_depart_body.wav", "highpass_hz": 50.0, "gain_db": 0.0, "offset_s": 0.0},
                    {"file": "eldritch_depart_body.wav", "pitch_semitones": -3.5, "lowpass_hz": 520.0, "gain_db": -2.5, "offset_s": 0.08},
                    {"synth": "sub_thump", "start_hz": 90.0, "end_hz": 30.0, "duration_s": 1.4, "gain_db": -3.0, "offset_s": 0.10},
                ],
            },
        ),
        (
            "SW_FF_Eldritch_DistantCall.wav",
            {
                "profile": "combat_foley",
                "max_duration_s": 5.8,
                "layers": [
                    {"file": "eldritch_distant_call.wav", "highpass_hz": 65.0, "lowpass_hz": 2800.0, "gain_db": -2.5, "offset_s": 0.0},
                    {"file": "eldritch_distant_call.wav", "pitch_semitones": -5.0, "lowpass_hz": 600.0, "gain_db": -5.0, "offset_s": 0.12},
                ],
            },
        ),
    ]

    for fname, recipe in recipes:
        out_wav = OUT_DIR / fname
        stats = sfx_master.mix_recipe(recipe, base_dir=RAW_DIR, out_path=out_wav)
        print(f"[EldritchSFX] Mastered {fname}: {json.dumps(stats)}", flush=True)


if __name__ == "__main__":
    main()
