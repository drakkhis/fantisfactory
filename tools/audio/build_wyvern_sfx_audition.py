#!/usr/bin/env python3
"""Generate A/B SFX Studio v2 auditions for the Wyvern Brood-Nest & Mini Wyvern Hatchlings.

Outputs all WAVs and an interactive comparison page at:
  build/wyvern_sfx_audition/audition.html
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
STUDIO_PY = Path("/mnt/Workspace/AI/sfx-studio/sfx_studio.py")
AUDITION_DIR = REPO_ROOT / "build" / "wyvern_sfx_audition"
RAW_DIR = AUDITION_DIR / "raw"
MASTER_DIR = AUDITION_DIR / "mastered"

sys.path.insert(0, str(REPO_ROOT / "tools" / "audio"))
import sfx_master  # noqa: E402


SOUNDS: list[dict] = [
    {
        "id": "wyvern_nest_wake",
        "title": "Wyvern Brood-Nest — Awakening / Petals Opening",
        "profile": "combat_foley",
        "duration": 2.2,
        "max_dur": 2.1,
        "loop": False,
        "moss_prompt": (
            "Thick gnarled dry wooden thorns and twisted tree branches creaking and groaning open loudly, "
            "accompanied by a deep hollow subterranean rumble and leathery reptile egg shifting in a stone nest, "
            "cinematic close foley recording, no music"
        ),
        "tango_prompt": (
            "Heavy dry wood branches creaking open slowly with deep earthy rumble and subtle reptilian hiss inside a nest, "
            "cinematic fantasy foley sound effect"
        ),
    },
    {
        "id": "wyvern_nest_spawn",
        "title": "Wyvern Brood-Nest — Egg Hatch & Wing Flurry Launch",
        "profile": "hero_oneshot",
        "duration": 2.0,
        "max_dur": 1.9,
        "loop": False,
        "moss_prompt": (
            "Large thick leathery dragon eggshell cracking and bursting open with wet organic crunch followed immediately "
            "by a sudden frantic burst of leathery bat-like dragon wings flapping into the air, punchy cinematic game foley"
        ),
        "tango_prompt": (
            "Loud organic eggshell cracking open burst followed immediately by rapid leathery reptile wings taking off flapping"
        ),
    },
    {
        "id": "wyvern_nest_death",
        "title": "Wyvern Brood-Nest — Nest Shatter & Collapse",
        "profile": "combat_foley",
        "duration": 2.6,
        "max_dur": 2.5,
        "loop": False,
        "moss_prompt": (
            "Heavy woven nest of dry thorny branches and loose stones violently splintering, snapping, and collapsing flat "
            "onto packed dirt with a dull low earthy thud and tumbling twigs, dry close foley"
        ),
        "tango_prompt": (
            "Large wooden branch nest snapping, splintering, and collapsing onto rocky dirt ground with heavy bass crumble"
        ),
    },
    {
        "id": "wyvern_hatchling_screech",
        "title": "Mini Wyvern Hatchling — Fierce Reptilian Hiss / Snarl (Zero Harsh Squeal)",
        "profile": "hero_oneshot",
        "duration": 1.5,
        "max_dur": 1.4,
        "loop": False,
        "moss_prompt": (
            "Small fierce winged lizard dragon hatchling letting out a raspy guttural reptilian hiss and aggressive low throat snarl, "
            "komodo dragon and young alligator growl with leathery snap, warm mid-range voice, no high pitched whistle or squeal"
        ),
        "tango_prompt": (
            "Small fierce baby dragon wyvern snarling and hissing aggressively with raspy reptilian throat growl, mid-range creature voice"
        ),
    },
    {
        "id": "wyvern_hatchling_flap",
        "title": "Mini Wyvern Hatchling — Seamless Leathery Wing-Flutter Loop",
        "profile": "ambient_loop",
        "duration": 3.2,
        "max_dur": 2.8,
        "loop": True,
        "moss_prompt": (
            "Steady rhythmic continuous flapping of small leathery bat and miniature wyvern wings fluttering through air, "
            "soft warm whooshing wingbeats at steady tempo, clean dry close foley loop, no birdsong, no vocals"
        ),
        "tango_prompt": (
            "Continuous steady rhythmic flapping of small leathery bat dragon wings hovering in air, clean dry wingbeat loop"
        ),
    },
]


def run_engine_batch(engine: str, jobs: list[dict]) -> None:
    batch_file = RAW_DIR / f"batch_{engine}.json"
    batch_file.write_text(json.dumps(jobs, indent=2), encoding="utf-8")
    cmd = [sys.executable, str(STUDIO_PY), "--engine", engine, "--batch", str(batch_file)]
    print(f"\n=== Running {engine} batch ({len(jobs)} prompts) ===")
    sys.stdout.flush()
    subprocess.run(cmd, check=True)


def spectral_tag(wav_path: Path) -> str:
    arr = sfx_master.decode_audio(wav_path, sr=48000, channels=1)
    if arr.size < 256:
        return ""
    spec = np.abs(np.fft.rfft(arr)) ** 2
    freqs = np.fft.rfftfreq(arr.size, d=1.0 / 48000.0)
    tot = float(spec.sum()) + 1e-12
    peak_hz = float(freqs[int(np.argmax(spec))])
    screech_pct = 100.0 * float(spec[(freqs >= 1500.0) & (freqs <= 6000.0)].sum()) / tot
    return f"peak {peak_hz:.0f} Hz · 1.5–6 kHz {screech_pct:.1f}%"


def master_take(src: Path, dst: Path, profile_name: str, max_dur: float, is_loop: bool) -> dict:
    arr = sfx_master.decode_audio(src, sr=48000, channels=1)
    prof = sfx_master.PROFILES[profile_name]
    out = sfx_master.master_audio(
        arr,
        profile=prof,
        sr=48000,
        max_duration_s=max_dur,
    )
    sfx_master.write_wav_pcm16(dst, out, sr=48000)
    return sfx_master.analyze_wav(dst)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-gen", action="store_true", help="Skip GPU generation and rebuild masters/layers/HTML only")
    ap.add_argument("--variants", type=int, default=2, help="Takes per engine per sound (default 2)")
    args = ap.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MASTER_DIR.mkdir(parents=True, exist_ok=True)

    if not args.skip_gen:
        moss_jobs = [
            {
                "prompt": s["moss_prompt"],
                "duration": s["duration"],
                "steps": 60,
                "cfg_scale": 4.5,
                "variants": args.variants,
                "seed": 6100 + idx * 10,
                "out": str(RAW_DIR / f"{s['id']}_moss.wav"),
            }
            for idx, s in enumerate(SOUNDS)
        ]
        tango_jobs = [
            {
                "prompt": s["tango_prompt"],
                "duration": s["duration"],
                "steps": 50,
                "cfg_scale": 4.5,
                "variants": args.variants,
                "seed": 7100 + idx * 10,
                "out": str(RAW_DIR / f"{s['id']}_tango.wav"),
            }
            for idx, s in enumerate(SOUNDS)
        ]
        run_engine_batch("moss", moss_jobs)
        run_engine_batch("tangoflux", tango_jobs)

    groups: list[dict] = []
    for s in SOUNDS:
        sid = s["id"]
        prof = s["profile"]
        max_dur = s["max_dur"]
        is_loop = bool(s["loop"])
        items: list[dict] = []

        moss_paths: list[Path] = []
        tango_paths: list[Path] = []
        for v in range(1, args.variants + 1):
            rm = RAW_DIR / (f"{sid}_moss_{v:02d}.wav" if args.variants > 1 else f"{sid}_moss.wav")
            if rm.exists():
                dst = MASTER_DIR / f"{sid}_moss_{v:02d}.wav"
                master_take(rm, dst, prof, max_dur, is_loop)
                moss_paths.append(rm)
                items.append({
                    "tag": "MOSS v2",
                    "label": f"MOSS-SoundEffect-v2.0 Take {v}",
                    "path": str(dst),
                    "notes": f"Native 48 kHz mastered ({prof}) · {spectral_tag(dst)}",
                })
            rt = RAW_DIR / (f"{sid}_tango_{v:02d}.wav" if args.variants > 1 else f"{sid}_tango.wav")
            if rt.exists():
                dst = MASTER_DIR / f"{sid}_tango_{v:02d}.wav"
                master_take(rt, dst, prof, max_dur, is_loop)
                tango_paths.append(rt)
                items.append({
                    "tag": "TANGOFLUX",
                    "label": f"TangoFlux Take {v}",
                    "path": str(dst),
                    "notes": f"Fast Flow-Matching mastered ({prof}) · {spectral_tag(dst)}",
                })

        if moss_paths and tango_paths:
            m1 = moss_paths[0]
            t1 = tango_paths[0]
            layered_dst = MASTER_DIR / f"{sid}_LAYERED.wav"

            if sid == "wyvern_nest_wake":
                recipe = {
                    "profile": "combat_foley",
                    "max_duration_s": 2.1,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0, "highpass_hz": 65.0},
                        {"file": str(t1), "gain_db": -3.5, "semitones": -2.5, "lowpass_hz": 700.0, "offset_s": 0.05},
                        {"synth": "sub_thump", "duration_s": 0.65, "start_hz": 78.0, "end_hz": 32.0, "gain_db": -6.5, "offset_s": 0.08},
                    ],
                }
                note = "MOSS v2 thorny wood creak + TangoFlux -2.5st nest rumble + warm earth shift"
            elif sid == "wyvern_nest_spawn":
                recipe = {
                    "profile": "hero_oneshot",
                    "max_duration_s": 1.9,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0, "highpass_hz": 80.0},
                        {"file": str(t1), "gain_db": -3.0, "semitones": -1.5, "lowpass_hz": 2600.0, "offset_s": 0.03},
                        {"synth": "sub_thump", "duration_s": 0.28, "start_hz": 105.0, "end_hz": 44.0, "gain_db": -6.0, "offset_s": 0.00},
                    ],
                }
                note = "Shell pop sub-transient + MOSS v2 crack/wing-burst + TangoFlux leathery takeoff body"
            elif sid == "wyvern_nest_death":
                recipe = {
                    "profile": "combat_foley",
                    "max_duration_s": 2.5,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0, "highpass_hz": 55.0},
                        {"file": str(t1), "gain_db": -3.0, "semitones": -2.0, "lowpass_hz": 900.0, "offset_s": 0.02},
                        {"synth": "sub_thump", "duration_s": 0.60, "start_hz": 85.0, "end_hz": 30.0, "gain_db": -4.0, "offset_s": 0.05},
                    ],
                }
                note = "MOSS v2 splintering briars + TangoFlux -2st wood collapse + earth thump"
            elif sid == "wyvern_hatchling_screech":
                # Keep warm & fierce: gentle 2.6 kHz lowpass on secondary layer, no piercing whistle
                recipe = {
                    "profile": "hero_oneshot",
                    "max_duration_s": 1.4,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0, "highpass_hz": 120.0, "lowpass_hz": 3400.0},
                        {"file": str(t1), "gain_db": -3.0, "semitones": -2.5, "lowpass_hz": 1600.0, "offset_s": 0.02},
                    ],
                }
                note = "MOSS v2 raspy hatchling hiss (3.4 kHz tame) + TangoFlux -2.5st scaly throat snarl"
            else:  # wyvern_hatchling_flap (seamless loop)
                recipe = {
                    "profile": "ambient_loop",
                    "max_duration_s": 2.8,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0, "highpass_hz": 85.0, "lowpass_hz": 3200.0},
                        {"file": str(t1), "gain_db": -5.0, "semitones": -1.5, "lowpass_hz": 1400.0, "offset_s": 0.0},
                    ],
                }
                note = "Seamless 2.8s leathery wingbeat loop (MOSS v2 air flutter + TangoFlux warm wing-whoosh)"

            sfx_master.mix_recipe(recipe, base_dir=RAW_DIR, out_path=layered_dst)
            items.append({
                "tag": "AAA LAYERED",
                "label": "Multi-Layer Hybrid Master",
                "path": str(layered_dst),
                "notes": f"{note} · {spectral_tag(layered_dst)}",
            })

        groups.append({"title": s["title"], "items": items})

    html_path = sfx_master.build_audition_html(
        AUDITION_DIR,
        title="FantisFactory SFX Studio v2 — Wyvern Brood-Nest & Mini Wyvern Audition",
        groups=groups,
    )
    print(f"\n[DONE] Audition HTML ready: {html_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
