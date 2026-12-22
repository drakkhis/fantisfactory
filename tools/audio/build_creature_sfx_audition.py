#!/usr/bin/env python3
"""Generate A/B SFX Studio v2 auditions for Cyclops + Drakes/Hydras.

Compares:
  - OLD: Current Stable Audio Open (-19 LUFS) Cyclops WAVs
  - MOSS-SoundEffect-v2.0 (native 48 kHz) mastered to -10.5 / -12.0 LUFS
  - TangoFlux (fast 515M Flow-Matching) mastered to -10.5 / -12.0 LUFS
  - LAYERED: Multi-layer AAA sound design (body + formant-shifted sub-layer + sub-thump/ignition)

Outputs all WAVs and an interactive comparison page at:
  build/sfx_v2_audition/audition.html
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
STUDIO_PY = Path("/mnt/Workspace/AI/sfx-studio/sfx_studio.py")
AUDITION_DIR = REPO_ROOT / "build" / "sfx_v2_audition"
RAW_DIR = AUDITION_DIR / "raw"
MASTER_DIR = AUDITION_DIR / "mastered"

sys.path.insert(0, str(REPO_ROOT / "tools" / "audio"))
import sfx_master  # noqa: E402


SOUNDS: list[dict] = [
    # --- CYCLOPS ---
    {
        "id": "cyclops_roar",
        "title": "Cyclops — Giant Roar",
        "old": REPO_ROOT / "assets/audio/sfx_mastered/Creatures/SW_FF_Cyclops_Roar_01.wav",
        "profile": "hero_oneshot",
        "duration": 3.0,
        "max_dur": 3.2,
        "moss_prompt": (
            "Massive twelve-meter giant cyclops unleashing a deafening, guttural, deep resonant roar "
            "with raspy chest growl and thunderous bass rumble, aggressive cinematic monster vocalization, close recording"
        ),
        "tango_prompt": (
            "Giant monster cyclops roaring loudly with deep guttural growl and powerful bass rumble, intense movie sound effect"
        ),
    },
    {
        "id": "cyclops_hurt",
        "title": "Cyclops — Heavy Pain Grunt / Hurt",
        "old": REPO_ROOT / "assets/audio/sfx_mastered/Creatures/SW_FF_Cyclops_Hurt_01.wav",
        "profile": "hero_oneshot",
        "duration": 2.2,
        "max_dur": 2.2,
        "moss_prompt": (
            "Enormous giant monster bellowing a sudden pained guttural grunt and angry snarl after taking a heavy blow, "
            "deep booming chest voice, dry close studio monster vocal"
        ),
        "tango_prompt": (
            "Huge giant beast grunting and snarling in sudden pain, deep booming monster vocal groan"
        ),
    },
    {
        "id": "cyclops_death",
        "title": "Cyclops — Dying Bellow & Heavy Collapse",
        "old": REPO_ROOT / "assets/audio/sfx_mastered/Creatures/SW_FF_Cyclops_Death_01.wav",
        "profile": "hero_oneshot",
        "duration": 3.8,
        "max_dur": 3.8,
        "moss_prompt": (
            "Colossal giant monster letting out a final agonizing deep guttural groan fading downward followed by a heavy "
            "earth-shaking body thud slamming onto dirt and stone ground"
        ),
        "tango_prompt": (
            "Giant monster dying groan falling in pitch followed by massive heavy body crashing onto rocky ground"
        ),
    },
    {
        "id": "cyclops_stomp",
        "title": "Cyclops — Earth-Shaking Footstep Stomp",
        "old": REPO_ROOT / "assets/audio/sfx_mastered/Creatures/SW_FF_Cyclops_Stomp_01.wav",
        "profile": "combat_foley",
        "duration": 1.6,
        "max_dur": 1.35,
        "moss_prompt": (
            "Single massive giant heavy footstep stomping hard onto packed earth and gravel, deep seismic low bass thud "
            "with crunching dirt and small stones scattering, punchy cinematic foley"
        ),
        "tango_prompt": (
            "Single heavy giant footstep stomp hitting hard dirt and rock ground with deep bass impact and gravel crunch"
        ),
    },
    # --- SMALL WINGLESS DRAKE ---
    {
        "id": "drake_spit",
        "title": "Small Drake — Fiery Spit Launch",
        "old": None,
        "profile": "hero_oneshot",
        "duration": 1.8,
        "max_dur": 1.6,
        "moss_prompt": (
            "Fierce reptilian drake spitting a pressurized fireball blast, sharp wet reptilian hiss followed immediately by "
            "an explosive whooshing flame burst ignition, punchy close-mic creature attack"
        ),
        "tango_prompt": (
            "Reptilian dragon spitting a loud fireball blast, sharp hiss into explosive fire whoosh attack sound effect"
        ),
    },
    {
        "id": "drake_roar",
        "title": "Small Drake — Aggressive Snarl / Roar",
        "old": None,
        "profile": "hero_oneshot",
        "duration": 2.4,
        "max_dur": 2.4,
        "moss_prompt": (
            "Predatory wingless drake lizard unleashing a sharp ferocious reptilian shriek and raspy throat snarl, "
            "aggressive komodo dragon hiss blended with fierce crocodile bellow, crisp close recording"
        ),
        "tango_prompt": (
            "Ferocious reptilian drake dinosaur snarling and screeching aggressively with raspy hiss, game creature sound"
        ),
    },
    # --- ALPHA 3-HEADED HYDRA ---
    {
        "id": "hydra_roar",
        "title": "Alpha 3-Headed Hydra — Massive Multi-Head Roar",
        "old": None,
        "profile": "hero_oneshot",
        "duration": 3.2,
        "max_dur": 3.4,
        "moss_prompt": (
            "Terrifying gigantic three-headed hydra dragon unleashing a thunderous overlapping reptilian roar and cavernous hiss, "
            "massive deep dragon bellow with harsh scaly throat rasps, epic cinematic monster roar"
        ),
        "tango_prompt": (
            "Huge ferocious dragon hydra roaring loudly with deep thunderous bellow and harsh reptilian screech, epic sound effect"
        ),
    },
    {
        "id": "hydra_breath",
        "title": "Alpha 3-Headed Hydra — Roaring Fire Breath Torrent",
        "old": REPO_ROOT / "assets/audio/sfx_mastered/Creatures/SW_FF_Dragon_FireBreath_01.wav",
        "profile": "hero_oneshot",
        "duration": 3.6,
        "max_dur": 3.6,
        "moss_prompt": (
            "Massive dragon exhaling an intense pressurized flamethrower torrent of roaring fire, explosive initial flame ignition "
            "into a furious crackling jet of searing flames with deep fiery sub-bass rumble"
        ),
        "tango_prompt": (
            "Giant dragon breathing intense roaring fire torrent, explosive flame blast and loud rushing flamethrower roar"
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


def master_take(src: Path, dst: Path, profile_name: str, max_dur: float) -> dict:
    arr = sfx_master.decode_audio(src, sr=48000, channels=1)
    out = sfx_master.master_audio(arr, profile=sfx_master.PROFILES[profile_name], sr=48000, max_duration_s=max_dur)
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
                "seed": 4100 + idx * 10,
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
                "seed": 5100 + idx * 10,
                "out": str(RAW_DIR / f"{s['id']}_tango.wav"),
            }
            for idx, s in enumerate(SOUNDS)
        ]
        run_engine_batch("moss", moss_jobs)
        run_engine_batch("tangoflux", tango_jobs)

    # Master all raw takes & create AAA multi-layer mixes
    groups: list[dict] = []
    for s in SOUNDS:
        sid = s["id"]
        prof = s["profile"]
        max_dur = s["max_dur"]
        items: list[dict] = []

        if s["old"] and Path(s["old"]).exists():
            old_copy = MASTER_DIR / f"{sid}_OLD.wav"
            shutil.copyfile(s["old"], old_copy)
            items.append({
                "tag": "OLD",
                "label": "Current In-Game (Stable Audio Open)",
                "path": str(old_copy),
                "notes": "Baseline: previous -19 LUFS / -6 dBFS peak asset",
            })

        moss_paths: list[Path] = []
        tango_paths: list[Path] = []
        for v in range(1, args.variants + 1):
            rm = RAW_DIR / (f"{sid}_moss_{v:02d}.wav" if args.variants > 1 else f"{sid}_moss.wav")
            if rm.exists():
                dst = MASTER_DIR / f"{sid}_moss_{v:02d}.wav"
                master_take(rm, dst, prof, max_dur)
                moss_paths.append(rm)
                items.append({
                    "tag": "MOSS v2",
                    "label": f"MOSS-SoundEffect-v2.0 Take {v}",
                    "path": str(dst),
                    "notes": f"Native 48 kHz mastered ({prof})",
                })
            rt = RAW_DIR / (f"{sid}_tango_{v:02d}.wav" if args.variants > 1 else f"{sid}_tango.wav")
            if rt.exists():
                dst = MASTER_DIR / f"{sid}_tango_{v:02d}.wav"
                master_take(rt, dst, prof, max_dur)
                tango_paths.append(rt)
                items.append({
                    "tag": "TANGOFLUX",
                    "label": f"TangoFlux Take {v}",
                    "path": str(dst),
                    "notes": f"Fast Flow-Matching mastered ({prof})",
                })

        # Build signature Multi-Layer AAA mixes for every sound
        if moss_paths and tango_paths:
            m1 = moss_paths[0]
            m2 = moss_paths[-1]
            t1 = tango_paths[0]
            layered_dst = MASTER_DIR / f"{sid}_LAYERED.wav"

            if sid == "cyclops_roar":
                recipe = {
                    "profile": "hero_oneshot",
                    "max_duration_s": 3.2,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0, "highpass_hz": 90.0},
                        {"file": str(t1), "gain_db": -3.5, "semitones": -4.5, "lowpass_hz": 320.0, "offset_s": 0.04},
                        {"synth": "sub_thump", "duration_s": 0.70, "start_hz": 72.0, "end_hz": 28.0, "gain_db": -5.5, "offset_s": 0.05},
                    ],
                }
                note = "MOSS v2 vocal body + TangoFlux -4.5st chest sub-growl + seismic chest thump"
            elif sid == "cyclops_stomp":
                recipe = {
                    "profile": "combat_foley",
                    "max_duration_s": 1.35,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0, "highpass_hz": 55.0},
                        {"file": str(t1), "gain_db": -4.0, "semitones": -2.5, "lowpass_hz": 260.0, "offset_s": 0.0},
                        {"synth": "sub_thump", "duration_s": 0.65, "start_hz": 84.0, "end_hz": 28.0, "gain_db": -2.5, "offset_s": 0.0},
                    ],
                }
                note = "MOSS v2 dirt/stone crunch + TangoFlux weight + 84->28 Hz seismic sub-drop (full tail preserved)"
            elif sid == "hydra_roar":
                # 3 staggered, pitch-spread heads roaring together!
                recipe = {
                    "profile": "hero_oneshot",
                    "max_duration_s": 3.5,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0, "semitones": 0.0, "offset_s": 0.00},
                        {"file": str(m2), "gain_db": -2.5, "semitones": +2.2, "highpass_hz": 180.0, "offset_s": 0.14},
                        {"file": str(t1), "gain_db": -2.0, "semitones": -3.8, "lowpass_hz": 650.0, "offset_s": 0.24},
                        {"synth": "sub_thump", "duration_s": 0.80, "start_hz": 68.0, "end_hz": 28.0, "gain_db": -6.0, "offset_s": 0.08},
                    ],
                }
                note = "3-Headed Chorus: center head (0st) + high raspy head (+2.2st) + deep bass head (-3.8st) + sub-weight"
            elif sid == "hydra_breath":
                recipe = {
                    "profile": "hero_oneshot",
                    "max_duration_s": 3.6,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0, "highpass_hz": 70.0},
                        {"file": str(t1), "gain_db": -3.0, "semitones": -2.0, "lowpass_hz": 900.0, "offset_s": 0.02},
                        {"synth": "sub_thump", "duration_s": 0.55, "start_hz": 95.0, "end_hz": 36.0, "gain_db": -4.0, "offset_s": 0.00},
                    ],
                }
                note = "Explosive ignition sub-blast + MOSS v2 crackling flame jet + TangoFlux deep furnace roar"
            elif sid == "drake_spit":
                recipe = {
                    "profile": "hero_oneshot",
                    "max_duration_s": 1.6,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0},
                        {"file": str(t1), "gain_db": -3.5, "highpass_hz": 160.0, "offset_s": 0.02},
                        {"synth": "sub_thump", "duration_s": 0.30, "start_hz": 110.0, "end_hz": 42.0, "gain_db": -5.5, "offset_s": 0.04},
                    ],
                }
                note = "MOSS v2 wet hiss/fire blast + TangoFlux transient snap + punchy fireball pop"
            else:
                recipe = {
                    "profile": prof,
                    "max_duration_s": max_dur,
                    "layers": [
                        {"file": str(m1), "gain_db": 0.0, "highpass_hz": 70.0},
                        {"file": str(t1), "gain_db": -3.5, "semitones": -2.5, "lowpass_hz": 450.0, "offset_s": 0.02},
                    ],
                }
                note = "MOSS v2 crisp primary + TangoFlux -2.5st low-end reinforcement"

            sfx_master.mix_recipe(recipe, base_dir=RAW_DIR, out_path=layered_dst)
            items.append({
                "tag": "AAA LAYERED",
                "label": "Multi-Layer Hybrid Master",
                "path": str(layered_dst),
                "notes": note,
            })

        groups.append({"title": s["title"], "items": items})

    html_path = sfx_master.build_audition_html(
        AUDITION_DIR,
        title="FantisFactory SFX Studio v2 — Cyclops, Drake & Hydra Audition",
        groups=groups,
    )
    print(f"\n[DONE] Audition HTML ready: {html_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
