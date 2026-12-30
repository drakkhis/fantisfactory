#!/usr/bin/env python3
"""Synthesize & master the multi-speaker post-launch MSG_PA_Outro (Master Aldric + Eldritch Voice).

Outputs:
  assets/audio/ada_vo/wav_final/VO_MSG_PA_Outro.wav
  assets/audio/ada_vo/eldritch_outro_timings.json
Updates:
  docs/narrative/scripts/wave1_core_tiers_spire.json (MSG_PA_Outro entry only)
  assets/audio/ada_vo/ada_vo_manifest.json (MSG_PA_Outro entry only)
  FantisFactory/Source/FantisFactory/Private/FantisNarrativeManifestGenerated.inl
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
VO_ROOT = REPO_ROOT / "assets" / "audio" / "ada_vo"
WORK_DIR = VO_ROOT / "eldritch_outro_work"
WAV_FINAL_PATH = VO_ROOT / "wav_final" / "VO_MSG_PA_Outro.wav"
TIMINGS_JSON_PATH = VO_ROOT / "eldritch_outro_timings.json"
WAVE1_SCRIPT_PATH = REPO_ROOT / "docs" / "narrative" / "scripts" / "wave1_core_tiers_spire.json"
MASTER_MANIFEST_PATH = VO_ROOT / "ada_vo_manifest.json"
GENERATED_INL_PATH = (
    REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "FantisNarrativeManifestGenerated.inl"
)

SR = 48000

ELDRITCH_VOICE_INSTRUCT = (
    "Eerie, hollow, genderless ancient cosmic oracle speaking slowly in a hauntingly calm, "
    "resonant monotone whisper-baritone, dry studio recording with crisp enunciation and zero background music."
)

# Exact approved Phase 1 script (17 segments: 0..16)
SEGMENTS: list[dict[str, Any]] = [
    {
        "index": 0,
        "sender": "master",
        "text": "Look skyward, Apprentice! Watch my Spire split the clouds while Archmage Vaelen chokes on his gilded figs!",
        "tts": "Look skyward, Apprentice! Watch my Spire split the clouds while Archmage Vaelen chokes on his gilded figs!",
        "gap_after": 0.45,
    },
    {
        "index": 1,
        "sender": "master",
        "text": "Even the constellations are shuffling aside to spell my monogram—wait... why is the portal bleeding?!",
        "tts": "Even the constellations are shuffling aside to spell my monogram... [gasp] wait—why is the portal bleeding?!",
        "gap_after": 0.35,
    },
    {
        "index": 2,
        "sender": "pause",
        "text": " ",
        "duration": 4.0,
    },
    {
        "index": 3,
        "sender": "master",
        "text": "What in the sunken stars IS that?! That is NOT on my blueprint! Shoo! Shoo, you oversized abyssal squid!",
        "tts": "What in the sunken stars IS that?! That is NOT on my blueprint! Shoo! Shoo, you oversized abyssal squid!",
        "gap_after": 0.30,
    },
    {
        "index": 4,
        "sender": "pause",
        "text": " ",
        "duration": 2.5,
    },
    {
        "index": 5,
        "sender": "alien",
        "text": "The windows broke. The spire drank deeply.",
        "tts": "The windows broke. The spire drank deeply.",
        "gap_after": 0.70,
    },
    {
        "index": 6,
        "sender": "alien",
        "text": "Look upon your temple, little effigy... the mortar is warm with blood.",
        "tts": "Look upon your temple, little effigy... the mortar is warm with blood.",
        "gap_after": 0.70,
    },
    {
        "index": 7,
        "sender": "alien",
        "text": "Every forge beat like a heart. Every conduit carried our veins across the soil.",
        "tts": "Every forge beat like a heart. Every conduit carried our veins across the soil.",
        "gap_after": 0.70,
    },
    {
        "index": 8,
        "sender": "alien",
        "text": "You built an altar tall enough to wake the choir... and fed it well.",
        "tts": "You built an altar tall enough to wake the choir... and fed it well.",
        "gap_after": 0.75,
    },
    {
        "index": 9,
        "sender": "alien",
        "text": "The temple has its blood. Our deep-song begins. We shall return to harvest.",
        "tts": "The temple has its blood. Our deep-song begins. We shall return to harvest.",
        "gap_after": 0.60,
    },
    {
        "index": 10,
        "sender": "pause",
        "text": " ",
        "duration": 8.0,
    },
    {
        "index": 11,
        "sender": "master",
        "text": "Ahem! Precisely as I calculated! Did you witness the majesty of my newly bound celestial familiar?",
        "tts": "[clear throat] Ahem! Precisely as I calculated! Did you witness the majesty of my newly bound celestial familiar?",
        "gap_after": 0.45,
    },
    {
        "index": 12,
        "sender": "master",
        "text": "Imagine Lady Morwenna's face right now as a ten-mile abyssal leviathan circles the High Conclave's rose garden!",
        "tts": "[chuckle] Imagine Lady Morwenna's face right now as a ten-mile abyssal leviathan circles the High Conclave's rose garden!",
        "gap_after": 0.45,
    },
    {
        "index": 13,
        "sender": "master",
        "text": "Right now the Council of Nine are huddled under their mahogany tables, frantically drafting my unanimous coronation as Supreme Archmage!",
        "tts": "Right now the Council of Nine are huddled under their mahogany tables, frantically drafting my unanimous coronation as Supreme Archmage!",
        "gap_after": 0.45,
    },
    {
        "index": 14,
        "sender": "master",
        "text": "Oh, your boots lugged a plank or two, Apprentice. Let no chronicler say I forgot the cheap labor, though my brilliance guided every humming Astral Conduit Belt.",
        "tts": "Oh, your boots lugged a plank or two, Apprentice. Let no chronicler say I forgot the cheap labor, though my brilliance guided every humming Astral Conduit Belt.",
        "gap_after": 0.45,
    },
    {
        "index": 15,
        "sender": "master",
        "text": "You may remain in Elderglen to sweep the scorch marks, polish the Keep, and perhaps avoid staring straight into that portal for too long.",
        "tts": "You may remain in Elderglen to sweep the scorch marks, polish the Keep, and perhaps avoid staring straight into that portal for too long.",
        "gap_after": 0.45,
    },
    {
        "index": 16,
        "sender": "master",
        "text": "Farewell from immortality, Apprentice! Try not to topple my boilers while I claim the heavens!",
        "tts": "Farewell from immortality, Apprentice! Try not to topple my boilers while I claim the heavens!",
        "gap_after": 0.35,
    },
]


def run_cmd(cmd: list[str]) -> None:
    print(f"[CMD] {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, check=True)


def read_wav_f32(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw != 2:
        raise ValueError(f"{path}: expected 16-bit PCM, got {sw * 8}-bit")
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    return arr, sr


def write_wav_s16(path: Path, samples: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def ffmpeg_filter_to_array(in_wav: Path, af: str) -> np.ndarray:
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-i",
        str(in_wav),
        "-af",
        af,
        "-ac",
        "1",
        "-ar",
        str(SR),
        "-f",
        "f32le",
        "pipe:1",
    ]
    res = subprocess.run(cmd, check=True, stdout=subprocess.PIPE)
    return np.frombuffer(res.stdout, dtype=np.float32).copy()


def process_eldritch_segment(raw_wav: Path, out_wav: Path) -> float:
    """Apply Satisfactory Alien-Entity inspired multi-layer spectral DSP + reversed pre-echo."""
    # Trim leading/trailing silence cleanly and pad 0.65s lead + 1.0s tail for reversed pre-echo & reverb
    clean_base_path = out_wav.with_suffix(".clean.wav")
    run_cmd([
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-i",
        str(raw_wav),
        "-af",
        (
            "highpass=f=85,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.04,"
            "areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.06,areverse,"
            "atempo=0.94,adelay=550|550,apad=pad_dur=1.05"
        ),
        "-ac",
        "1",
        "-ar",
        str(SR),
        "-c:a",
        "pcm_s16le",
        str(clean_base_path),
    ])

    # Layer 1: Primary ghostly center voice (crystal intelligible, resonant bandpass)
    center = ffmpeg_filter_to_array(
        clean_base_path,
        "highpass=f=180,lowpass=f=5400,equalizer=f=2400:t=q:w=1.2:g=2.5,aecho=0.8:0.75:45|90:0.22|0.12",
    )

    # Layer 2: Deep abyssal choir (-5.0 semitones formant shift, +18ms delay)
    low_ratio = 2.0 ** (-5.0 / 12.0)
    low_choir = ffmpeg_filter_to_array(
        clean_base_path,
        f"asetrate={SR}*{low_ratio:.6f},aresample={SR},atempo={1.0 / low_ratio:.6f},highpass=f=60,lowpass=f=1800,adelay=18|18",
    )

    # Layer 3: Ethereal fifth harmonic whisper (+7.0 semitones, +28ms delay)
    hi_ratio = 2.0 ** (7.0 / 12.0)
    hi_whisper = ffmpeg_filter_to_array(
        clean_base_path,
        f"asetrate={SR}*{hi_ratio:.6f},aresample={SR},atempo={1.0 / hi_ratio:.6f},highpass=f=900,lowpass=f=6200,adelay=28|28",
    )

    # Layer 4: Iconic reversed-reverb pre-echo ghost whispers creeping in before each syllable!
    pre_echo = ffmpeg_filter_to_array(
        clean_base_path,
        "highpass=f=450,lowpass=f=4200,areverse,aecho=0.8:0.88:55|110|190|290:0.42|0.34|0.24|0.16,areverse",
    )

    # Layer 5: Forward cavernous void reverb tail
    cavern = ffmpeg_filter_to_array(
        clean_base_path,
        "highpass=f=220,lowpass=f=3600,aecho=0.8:0.88:75|160|280|430:0.38|0.28|0.20|0.12",
    )

    n = max(len(center), len(low_choir), len(hi_whisper), len(pre_echo), len(cavern))

    def pad_to(arr: np.ndarray, target: int) -> np.ndarray:
        if len(arr) >= target:
            return arr[:target]
        return np.pad(arr, (0, target - len(arr)))

    c = pad_to(center, n)
    lo = pad_to(low_choir, n)
    hi = pad_to(hi_whisper, n)
    pre = pad_to(pre_echo, n)
    cav = pad_to(cavern, n)

    # Layer 6: Speech-envelope-followed sub-bass cosmic hum (62 Hz + 93 Hz)
    env = np.abs(c)
    win = int(0.08 * SR)
    kernel = np.ones(win, dtype=np.float32) / float(win)
    env_smooth = np.convolve(env, kernel, mode="same")
    env_norm = env_smooth / max(float(env_smooth.max()), 1e-4)
    t_ax = np.arange(n, dtype=np.float32) / float(SR)
    sub_hum = (0.65 * np.sin(2.0 * math.pi * 62.0 * t_ax) + 0.35 * np.sin(2.0 * math.pi * 93.0 * t_ax)) * env_norm

    mix = (
        c * 0.95
        + lo * 0.52
        + hi * 0.28
        + pre * 0.26
        + cav * 0.32
        + sub_hum * 0.14
    )

    # Trim excessive dead lead silence (leave 0.28s of creepy reversed pre-echo lead-in!) and soft fade edges
    raw_mix_path = out_wav.with_suffix(".mix.wav")
    write_wav_s16(raw_mix_path, mix, SR)

    run_cmd([
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-i",
        str(raw_mix_path),
        "-af",
        (
            "highpass=f=45,"
            "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.12,"
            "areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.25,areverse,"
            "loudnorm=I=-15.5:TP=-1.5:LRA=7"
        ),
        "-ac",
        "1",
        "-ar",
        str(SR),
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ])

    clean_base_path.unlink(missing_ok=True)
    raw_mix_path.unlink(missing_ok=True)
    samples, _ = read_wav_f32(out_wav)
    return len(samples) / float(SR)


def synthesize_all() -> dict[int, Path]:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    aldric_dir = WORK_DIR / "aldric"
    alien_raw_dir = WORK_DIR / "alien_raw"
    alien_dsp_dir = WORK_DIR / "alien_dsp"
    aldric_dir.mkdir(exist_ok=True)
    alien_raw_dir.mkdir(exist_ok=True)
    alien_dsp_dir.mkdir(exist_ok=True)

    # 1. Batch synthesize Master Aldric segments with aldric_rsc_baritone (chatterbox-turbo)
    aldric_manifest = WORK_DIR / "aldric_batch.json"
    aldric_jobs = [
        {"id": f"seg_{s['index']:02d}", "text": s["tts"], "voice": "aldric_rsc_baritone", "engine": "chatterbox-turbo", "fx": "clean"}
        for s in SEGMENTS
        if s["sender"] == "master"
    ]
    aldric_manifest.write_text(json.dumps(aldric_jobs, indent=2), encoding="utf-8")
    run_cmd([
        "voice-studio",
        "batch",
        "--manifest",
        str(aldric_manifest),
        "--out-dir",
        str(aldric_dir),
        "--default-voice",
        "aldric_rsc_baritone",
        "--default-engine",
        "chatterbox-turbo",
        "--default-fx",
        "clean",
        "--seed",
        "101",
        "--skip-existing",
    ])

    # 2. Batch synthesize Eldritch Voice base lines with qwen-design (consistent seed & instruct)
    alien_manifest = WORK_DIR / "alien_batch.json"
    alien_jobs = [
        {
            "id": f"seg_{s['index']:02d}",
            "text": s["tts"],
            "engine": "qwen-design",
            "instruct": ELDRITCH_VOICE_INSTRUCT,
            "fx": "none",
        }
        for s in SEGMENTS
        if s["sender"] == "alien"
    ]
    alien_manifest.write_text(json.dumps(alien_jobs, indent=2), encoding="utf-8")
    run_cmd([
        "voice-studio",
        "batch",
        "--manifest",
        str(alien_manifest),
        "--out-dir",
        str(alien_raw_dir),
        "--default-engine",
        "qwen-design",
        "--default-fx",
        "none",
        "--seed",
        "777",
        "--skip-existing",
    ])

    seg_wavs: dict[int, Path] = {}
    for s in SEGMENTS:
        idx = s["index"]
        if s["sender"] == "master":
            p = aldric_dir / f"seg_{idx:02d}.wav"
            if not p.is_file():
                raise FileNotFoundError(f"Missing Master Aldric segment WAV: {p}")
            seg_wavs[idx] = p
        elif s["sender"] == "alien":
            raw_p = alien_raw_dir / f"seg_{idx:02d}.wav"
            if not raw_p.is_file():
                raise FileNotFoundError(f"Missing raw Eldritch segment WAV: {raw_p}")
            dsp_p = alien_dsp_dir / f"seg_{idx:02d}_eldritch.wav"
            dur = process_eldritch_segment(raw_p, dsp_p)
            print(f"[EldritchDSP] seg_{idx:02d} -> {dsp_p.name} ({dur:.2f}s)", flush=True)
            seg_wavs[idx] = dsp_p
    return seg_wavs


def stitch_and_update_manifests(seg_wavs: dict[int, Path]) -> None:
    chunks: list[np.ndarray] = []
    sub_entries: list[dict[str, Any]] = []
    cursor_sec = 0.0

    for s in SEGMENTS:
        idx = s["index"]
        sender = s["sender"]
        if sender == "pause":
            dur = float(s["duration"])
            chunks.append(np.zeros(int(round(dur * SR)), dtype=np.float32))
            sub_entries.append({
                "index": idx,
                "sender": "pause",
                "text": " ",
                "timeStamp": round(cursor_sec, 4),
                "audioOffsetSec": round(cursor_sec, 4),
                "durationSec": round(dur, 4),
            })
            cursor_sec += dur
        else:
            samples, sr = read_wav_f32(seg_wavs[idx])
            if sr != SR:
                raise ValueError(f"Expected {SR} Hz for {seg_wavs[idx]}, got {sr}")
            dur = len(samples) / float(SR)
            gap = float(s.get("gap_after", 0.45))
            chunks.append(samples)
            chunks.append(np.zeros(int(round(gap * SR)), dtype=np.float32))
            sub_entries.append({
                "index": idx,
                "sender": sender,
                "text": s["text"],
                "timeStamp": round(cursor_sec, 4),
                "audioOffsetSec": round(cursor_sec, 4),
                "durationSec": round(dur, 4),
            })
            cursor_sec += dur + gap

    full_audio = np.concatenate(chunks)
    total_dur = len(full_audio) / float(SR)
    write_wav_s16(WAV_FINAL_PATH, full_audio, SR)
    print(f"[OutroVO] Stitched {WAV_FINAL_PATH} ({total_dur:.2f}s, {len(sub_entries)} segments)", flush=True)

    # Extract exact choreography cue anchors for C++ EvaluateEldritchEpilogueTimeline
    by_idx = {e["index"]: e for e in sub_entries}
    # Portal turns blood-crimson halfway through seg 1 ("...wait—why is the portal bleeding?!")
    corrupt_start = round(by_idx[1]["timeStamp"] + by_idx[1]["durationSec"] * 0.48, 3)
    # Claws grip arch & emergence starts at pause 2
    emerge_start = round(by_idx[2]["timeStamp"], 3)
    # Proclamation begins at seg 5 ("The windows broke. The spire drank deeply.")
    proclaim_start = round(by_idx[5]["timeStamp"], 3)
    # Departure begins at pause 10 (after "We shall return to harvest.")
    depart_start = round(by_idx[10]["timeStamp"], 3)
    # Aldric resumes bragging at seg 11; full departure arc settles onto out-of-bounds patrol ~12s after depart_start
    aldric_victory = round(by_idx[11]["timeStamp"], 3)
    depart_end = round(depart_start + 14.0, 3)

    timings = {
        "corruptStartSec": corrupt_start,
        "emergeStartSec": emerge_start,
        "proclaimStartSec": proclaim_start,
        "departStartSec": depart_start,
        "aldricVictorySec": aldric_victory,
        "departEndSec": depart_end,
        "totalDurationSec": round(total_dur, 4),
        "subtitles": sub_entries,
    }
    TIMINGS_JSON_PATH.write_text(json.dumps(timings, indent=2), encoding="utf-8")
    print(f"[OutroVO] Wrote exact choreography cues -> {TIMINGS_JSON_PATH}", flush=True)
    print(
        f"  CUES: corrupt={corrupt_start:.2f}s, emerge={emerge_start:.2f}s, "
        f"proclaim={proclaim_start:.2f}s, depart={depart_start:.2f}s..{depart_end:.2f}s, "
        f"aldricVictory={aldric_victory:.2f}s, total={total_dur:.2f}s",
        flush=True,
    )

    # Full codex message body (formatted cleanly with speaker prefixes)
    codex_parts: list[str] = []
    for e in sub_entries:
        if e["sender"] == "master":
            codex_parts.append(f"Master Aldric: {e['text']}")
        elif e["sender"] == "alien":
            codex_parts.append(f"Eldritch Voice: {e['text']}")
    codex_body = "\n\n".join(codex_parts)

    # 1. Update wave1_core_tiers_spire.json (MSG_PA_Outro only)
    wave1 = json.loads(WAVE1_SCRIPT_PATH.read_text(encoding="utf-8"))
    updated_w1 = False
    for msg in wave1.get("messages", []):
        if msg.get("assetName") == "MSG_PA_Outro":
            msg["title"] = "The Great Work Completed"
            msg["message"] = codex_body
            msg["subtitles"] = [
                {"index": e["index"], "sender": e["sender"], "text": e["text"]}
                for e in sub_entries
            ]
            updated_w1 = True
            break
    if not updated_w1:
        raise RuntimeError("MSG_PA_Outro not found in wave1_core_tiers_spire.json")
    WAVE1_SCRIPT_PATH.write_text(json.dumps(wave1, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 2. Update ada_vo_manifest.json (MSG_PA_Outro only)
    master = json.loads(MASTER_MANIFEST_PATH.read_text(encoding="utf-8"))
    updated_m = False
    for msg in master.get("messages", []):
        if msg.get("assetName") == "MSG_PA_Outro":
            msg["title"] = "The Great Work Completed"
            msg["message"] = codex_body
            msg["audioMode"] = "custom_full"
            msg["wavPath"] = "assets/audio/ada_vo/wav_final/VO_MSG_PA_Outro.wav"
            msg["ueSoundWavePath"] = "/FantisFactoryMedia/Audio/VO/VO_MSG_PA_Outro.VO_MSG_PA_Outro"
            msg["totalDurationSec"] = round(total_dur, 4)
            msg["subtitles"] = sub_entries
            updated_m = True
            break
    if not updated_m:
        raise RuntimeError("MSG_PA_Outro not found in ada_vo_manifest.json")
    MASTER_MANIFEST_PATH.write_text(json.dumps(master, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 3. Regenerate FantisNarrativeManifestGenerated.inl via build_ada_vo.emit_generated_inl
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_ada_vo import emit_generated_inl

    emit_generated_inl(master["messages"], GENERATED_INL_PATH)
    print(f"[OutroVO] Regenerated {GENERATED_INL_PATH}", flush=True)


def main() -> None:
    seg_wavs = synthesize_all()
    stitch_and_update_manifests(seg_wavs)


if __name__ == "__main__":
    main()
