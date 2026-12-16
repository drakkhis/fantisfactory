#!/usr/bin/env python3
"""Build Master Aldric voiceover WAVs via voice-studio and emit UE5/C++ manifests."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any, Callable

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = REPO_ROOT / "docs" / "narrative" / "scripts"
VO_ROOT = REPO_ROOT / "assets" / "audio" / "ada_vo"
MANIFESTS_DIR = VO_ROOT / "manifests"
SEGMENTS_ROOT = VO_ROOT / "segments"
WAV_FINAL_DIR = VO_ROOT / "wav_final"
MASTER_MANIFEST_PATH = VO_ROOT / "ada_vo_manifest.json"
UE_IMPORT_MANIFEST_PATH = VO_ROOT / "ue_import_manifest_vo.json"
UE_IMPORT_NEW_WAVES_MANIFEST_PATH = VO_ROOT / "ue_import_manifest_new_waves.json"
GENERATED_INL_PATH = (
    REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "FantisNarrativeManifestGenerated.inl"
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from intro_soundscape import mix_voice_with_soundscape, render_intro_soundscape  # noqa: E402
from validate_narrative_scripts import validate_scripts  # noqa: E402


def ffprobe_wav(wav_path: Path) -> dict[str, Any]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "a:0",
        "-show_entries",
        "stream=codec_name,sample_rate,channels:format=duration",
        "-of",
        "json",
        str(wav_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    info = json.loads(proc.stdout)
    streams = info.get("streams") or []
    if not streams:
        raise RuntimeError(f"No audio stream found in {wav_path}")
    s = streams[0]
    dur = float(info["format"]["duration"])
    return {
        "codec_name": s["codec_name"],
        "sample_rate": int(s["sample_rate"]),
        "channels": int(s["channels"]),
        "duration_sec": dur,
    }


def verify_wav_metrics(wav_path: Path, text: str | None = None) -> tuple[dict[str, Any], list[str]]:
    metrics = ffprobe_wav(wav_path)
    warnings: list[str] = []
    if metrics["codec_name"] != "pcm_s16le":
        raise RuntimeError(f"{wav_path}: expected pcm_s16le, got {metrics['codec_name']}")
    if metrics["sample_rate"] != 48000:
        raise RuntimeError(f"{wav_path}: expected 48000 Hz, got {metrics['sample_rate']}")
    if metrics["channels"] != 1:
        raise RuntimeError(f"{wav_path}: expected 1 channel, got {metrics['channels']}")
    if metrics["duration_sec"] <= 0.18:
        raise RuntimeError(f"{wav_path}: suspiciously short duration {metrics['duration_sec']:.3f}s")

    if text is not None:
        words = len(text.split())
        wps = words / max(metrics["duration_sec"], 0.001)
        if words >= 4 and (wps < 1.0 or wps > 5.2):
            warnings.append(
                f"Speech-rate anomaly on {wav_path.name}: {words} words in {metrics['duration_sec']:.2f}s ({wps:.2f} wps)"
            )
    return metrics, warnings


def stitch_segmented_message_wav(
    segments_plan: list[tuple[str, Path | None, float]],
    out_wav: Path,
    pause_sec: float,
) -> tuple[float, list[tuple[float, float]]]:
    """Stitch master WAVs and pause slots in-memory into a 48 kHz mono 16-bit PCM WAV.

    Returns (total_duration_sec, [(audio_offset_sec, duration_sec), ...] per entry in segments_plan).
    """
    sr = 48000
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    pause_samples = int(round(pause_sec * sr))
    tail_samples = int(round(0.25 * sr))

    chunks: list[np.ndarray] = []
    offsets_and_durs: list[tuple[float, float]] = []
    cursor_samples = 0

    for idx, (kind, wav_path, explicit_pause_sec) in enumerate(segments_plan):
        if kind == "pause":
            dur_s = max(0.25, explicit_pause_sec)
            n_samp = max(1, int(round(dur_s * sr)))
            chunks.append(np.zeros(n_samp, dtype=np.float32))
            offsets_and_durs.append((cursor_samples / sr, n_samp / sr))
            cursor_samples += n_samp
            continue

        assert wav_path is not None
        arr = read_wav_float32(wav_path, expected_sr=sr)
        fade_in_n = min(len(arr), int(round(0.008 * sr)))
        if fade_in_n > 0:
            arr[:fade_in_n] *= np.linspace(0.0, 1.0, fade_in_n, dtype=np.float32)
        fade_out_n = min(len(arr), int(round(0.012 * sr)))
        if fade_out_n > 0:
            arr[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n, dtype=np.float32)

        off_sec = cursor_samples / sr
        dur_sec = len(arr) / sr
        chunks.append(arr)
        offsets_and_durs.append((off_sec, dur_sec))
        cursor_samples += len(arr)

        if idx + 1 < len(segments_plan) and pause_samples > 0 and segments_plan[idx + 1][0] != "pause":
            chunks.append(np.zeros(pause_samples, dtype=np.float32))
            cursor_samples += pause_samples

    if tail_samples > 0:
        chunks.append(np.zeros(tail_samples, dtype=np.float32))

    combined = np.concatenate(chunks) if chunks else np.zeros(int(round(0.30 * sr)), dtype=np.float32)
    combined = np.clip(combined, -0.99, 0.99)
    pcm_out = np.round(combined * 32767.0).astype(np.int16)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm_out.tobytes())

    metrics, _ = verify_wav_metrics(out_wav)
    return metrics["duration_sec"], offsets_and_durs


def read_wav_float32(wav_path: Path, expected_sr: int = 48000) -> np.ndarray:
    """Read a 48 kHz 16-bit PCM mono WAV file as float32 samples normalized to [-1.0, 1.0]."""
    with wave.open(str(wav_path), "rb") as wf:
        if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getframerate() != expected_sr:
            raise RuntimeError(
                f"{wav_path}: expected 1ch/16-bit/{expected_sr}Hz, got "
                f"{wf.getnchannels()}ch/{wf.getsampwidth() * 8}-bit/{wf.getframerate()}Hz"
            )
        pcm = wf.readframes(wf.getnframes())
    return np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0


def retime_wav_atempo(wav_path: Path, tempo: float, expected_sr: int = 48000) -> np.ndarray:
    """Stretch or compress WAV playback speed via ffmpeg atempo and return float32 samples."""
    filters: list[str] = []
    remaining = tempo
    while remaining > 2.0:
        filters.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5:
        filters.append("atempo=0.5")
        remaining /= 0.5
    filters.append(f"atempo={remaining:.5f}")
    af = ",".join(filters)

    with tempfile.TemporaryDirectory(prefix="fantis_retime_") as tmp_dir:
        tmp_wav = Path(tmp_dir) / "retimed.wav"
        cmd = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(wav_path),
            "-filter:a",
            af,
            "-c:a",
            "pcm_s16le",
            "-ar",
            str(expected_sr),
            "-ac",
            "1",
            str(tmp_wav),
        ]
        subprocess.run(cmd, check=True)
        return read_wav_float32(tmp_wav, expected_sr=expected_sr)


def stitch_fixed_timeline_wav(
    placements: list[tuple[float, float | None, Path, bool]],
    out_wav: Path,
    min_total_sec: float,
    mix_bed_fn: Callable[[int, int], np.ndarray] | None = None,
) -> tuple[float, list[str]]:
    """Place segment WAVs onto a sample-accurate 48 kHz mono timeline WAV."""
    sr = 48000
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []
    placed_buffers: list[tuple[int, np.ndarray]] = []
    max_end_sample = int(math.ceil(min_total_sec * sr))

    for start_sec, next_slot_sec, wav_path, hard_cut_at_slot in placements:
        arr = read_wav_float32(wav_path, expected_sr=sr)
        seg_dur = len(arr) / sr
        margin = 0.02 if hard_cut_at_slot else 0.08
        end_faded = False

        if next_slot_sec is not None:
            slot_budget = max(0.05, next_slot_sec - start_sec - margin)
            if seg_dur > slot_budget:
                if hard_cut_at_slot:
                    max_samples = max(1, int(round(slot_budget * sr)))
                    arr = arr[:max_samples].copy()
                    fade_n = min(len(arr), int(round(0.025 * sr)))
                    if fade_n > 0:
                        arr[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
                    end_faded = True
                else:
                    factor = seg_dur / slot_budget
                    if factor <= 1.20:
                        arr = retime_wav_atempo(wav_path, factor, expected_sr=sr)
                        if factor > 1.06:
                            warnings.append(
                                f"Retimed {wav_path.name} by {factor:.2f}x "
                                f"({seg_dur:.2f}s -> {len(arr) / sr:.2f}s) to fit [{start_sec:.2f}s -> {next_slot_sec:.2f}s]"
                            )
                    else:
                        warnings.append(
                            f"OVERFLOW on {wav_path.name}: {seg_dur:.2f}s vs {slot_budget:.2f}s slot "
                            f"({factor:.2f}x > 1.20x); applying 1.20x tempo + clamp."
                        )
                        arr = retime_wav_atempo(wav_path, 1.20, expected_sr=sr)

                    max_samples = max(1, int(round(slot_budget * sr)))
                    if len(arr) > max_samples:
                        arr = arr[:max_samples].copy()
                        fade_n = min(len(arr), int(round(0.020 * sr)))
                        if fade_n > 0:
                            arr[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
                        end_faded = True

        fade_in_n = min(len(arr), int(round(0.010 * sr)))
        if fade_in_n > 0:
            arr[:fade_in_n] *= np.linspace(0.0, 1.0, fade_in_n, dtype=np.float32)
        if not end_faded:
            fade_out_n = min(len(arr), int(round(0.015 * sr)))
            if fade_out_n > 0:
                arr[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n, dtype=np.float32)

        start_sample = max(0, int(round(start_sec * sr)))
        end_sample = start_sample + len(arr)
        max_end_sample = max(max_end_sample, end_sample)
        placed_buffers.append((start_sample, arr))

    total_samples = max(int(math.ceil(min_total_sec * sr)), max_end_sample + int(round(0.35 * sr)))
    mix = np.zeros(total_samples, dtype=np.float32)
    for start_sample, arr in placed_buffers:
        mix[start_sample : start_sample + len(arr)] += arr

    if mix_bed_fn is not None:
        bed = mix_bed_fn(total_samples, sr)
        mix = mix_voice_with_soundscape(mix, bed, sr=sr)

    mix = np.clip(mix, -0.99, 0.99)
    pcm_out = np.round(mix * 32767.0).astype(np.int16)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm_out.tobytes())

    metrics, _ = verify_wav_metrics(out_wav)
    return metrics["duration_sec"], warnings


def cpp_escape(text: str) -> str:
    out: list[str] = []
    for ch in text:
        code = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif 32 <= code <= 126:
            out.append(ch)
        else:
            out.append(f"\\u{code:04X}")
    return "".join(out)


def segment_id(asset_name: str, seg_idx: int) -> str:
    return f"{asset_name}__seg{seg_idx:02d}"


def build_batch_manifest(script_data: dict[str, Any], out_manifest: Path) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    for msg in script_data.get("messages", []):
        if msg.get("audioMode") not in ("custom_full", "fixed_timeline", "mixed_alien_preserve"):
            continue
        asset_name = msg["assetName"]
        for seg in msg.get("subtitles", []):
            if seg.get("sender") != "master":
                continue
            text = seg.get("text", "").strip()
            if not text:
                continue
            sid = segment_id(asset_name, int(seg["index"]))
            lines.append({
                "id": sid,
                "text": text,
                "voice": "fantis_wizard",
                "engine": "qwen-clone",
                "model_size": "1.7B",
                "fx": "clean",
                "out": f"{sid}.wav",
            })
    out_manifest.parent.mkdir(parents=True, exist_ok=True)
    out_manifest.write_text(json.dumps({"lines": lines}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return lines


def run_voice_studio_batch(batch_manifest: Path, segments_dir: Path) -> Path:
    segments_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "voice-studio",
        "batch",
        "--manifest",
        str(batch_manifest),
        "--out-dir",
        str(segments_dir),
        "--default-voice",
        "fantis_wizard",
        "--default-engine",
        "qwen-clone",
        "--default-fx",
        "clean",
        "--skip-existing",
    ]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    manifest_out = segments_dir / "manifest_out.json"
    if not manifest_out.exists():
        raise RuntimeError(f"Expected voice-studio manifest_out.json missing at {manifest_out}")
    return manifest_out


def load_segment_records(manifest_out_path: Path) -> dict[str, dict[str, Any]]:
    raw = json.loads(manifest_out_path.read_text(encoding="utf-8"))
    entries = raw.get("lines", raw) if isinstance(raw, dict) else raw
    by_id: dict[str, dict[str, Any]] = {}
    for item in entries:
        by_id[item["id"]] = item
    return by_id


def emit_generated_inl(master_entries: list[dict[str, Any]], inl_path: Path) -> None:
    lines: list[str] = [
        "// Auto-generated by tools/audio/build_ada_vo.py — do not edit manually.",
        "#pragma once",
        "",
        "struct FFantisSubtitleOverrideSpec",
        "{",
        "\tint32 Index;",
        "\tconst TCHAR* SenderKind;",
        "\tconst TCHAR* Text;",
        "\tfloat TimeStamp;",
        "\tfloat AudioOffsetSec;",
        "\tfloat DurationSec;",
        "};",
        "",
        "enum class EFantisNarrativeAudioMode : uint8",
        "{",
        "\tCustomFull = 0,",
        "\tSubtitleOnly = 1,",
        "\tFixedTimeline = 2,",
        "\tMixedAlienPreserve = 3,",
        "};",
        "",
        "struct FFantisNarrativeOverrideSpec",
        "{",
        "\tconst TCHAR* AssetName;",
        "\tconst TCHAR* Category;",
        "\tconst TCHAR* MessageObjectPath;",
        "\tconst TCHAR* Title;",
        "\tconst TCHAR* Message;",
        "\tEFantisNarrativeAudioMode AudioMode;",
        "\tconst TCHAR* SoundWaveAssetPath;",
        "\tfloat TotalDurationSec;",
        "\tconst FFantisSubtitleOverrideSpec* Subtitles;",
        "\tint32 NumSubtitles;",
        "};",
        "",
    ]

    for i, msg in enumerate(master_entries):
        arr_name = f"GFantisNarrativeSubtitles_{i}"
        lines.append(f"static const FFantisSubtitleOverrideSpec {arr_name}[] = {{")
        for seg in msg["subtitles"]:
            off_sec = float(seg.get("audioOffsetSec", seg["timeStamp"]))
            dur_sec = float(seg.get("durationSec", 0.0))
            lines.append(
                f"\t{{ {seg['index']}, TEXT(\"{cpp_escape(seg['sender'])}\"), "
                f"TEXT(\"{cpp_escape(seg['text'])}\"), {seg['timeStamp']:.4f}f, "
                f"{off_sec:.4f}f, {dur_sec:.4f}f }},"
            )
        lines.append("};")
        lines.append("")

    mode_map = {
        "custom_full": "EFantisNarrativeAudioMode::CustomFull",
        "fixed_timeline": "EFantisNarrativeAudioMode::FixedTimeline",
        "mixed_alien_preserve": "EFantisNarrativeAudioMode::MixedAlienPreserve",
    }
    lines.append("static const FFantisNarrativeOverrideSpec GFantisNarrativeOverrides[] = {")
    for i, msg in enumerate(master_entries):
        mode_enum = mode_map.get(msg["audioMode"], "EFantisNarrativeAudioMode::SubtitleOnly")
        sw_path = msg.get("ueSoundWavePath") or ""
        arr_name = f"GFantisNarrativeSubtitles_{i}"
        lines.append(
            f"\t{{ TEXT(\"{cpp_escape(msg['assetName'])}\"), TEXT(\"{cpp_escape(msg.get('category', 'Unknown'))}\"), "
            f"TEXT(\"{cpp_escape(msg['ueObjectPath'])}\"), "
            f"TEXT(\"{cpp_escape(msg['title'])}\"), TEXT(\"{cpp_escape(msg['message'])}\"), "
            f"{mode_enum}, TEXT(\"{cpp_escape(sw_path)}\"), {msg['totalDurationSec']:.4f}f, "
            f"{arr_name}, UE_ARRAY_COUNT({arr_name}) }},"
        )
    lines.append("};")
    lines.append("")

    inl_path.parent.mkdir(parents=True, exist_ok=True)
    inl_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build FantisFactory Master Aldric VO assets and manifests.")
    parser.add_argument("--scripts", nargs="*", type=Path, help="Script JSON files (defaults to docs/narrative/scripts/*.json)")
    parser.add_argument("--wave", default="", help="Process only matching wave name (default: all provided scripts)")
    parser.add_argument("--synth-wave", default="", help="Run voice-studio batch ONLY for matching wave name")
    parser.add_argument("--synth-only", action="store_true", help="Stop after running voice-studio batch synthesis")
    parser.add_argument(
        "--emit-ue-manifest-for",
        nargs="*",
        default=[],
        help="Also emit ue_import_manifest_new_waves.json scoped to these wave name(s)",
    )
    parser.add_argument("--pause-sec", type=float, default=0.25, help="Silence gap between stitched segments in seconds")
    parser.add_argument(
        "--segments-dir",
        type=Path,
        default=None,
        help="Optional single flat directory holding <AssetName>__seg<NN>.wav and manifest_out.json",
    )
    parser.add_argument("--voice", default="fantis_wizard", help="Voice Studio profile ID recorded in manifest")
    parser.add_argument("--engine", default="qwen-clone", help="TTS engine recorded in manifest")
    parser.add_argument("--skip-synth", action="store_true", help="Skip calling voice-studio batch; stitch/emit from existing WAVs")
    parser.add_argument("--validate-only", action="store_true", help="Validate scripts & write batch manifests without TTS/stitching")
    args = parser.parse_args()

    script_paths = args.scripts or sorted(SCRIPTS_DIR.glob("*.json"))
    errors = validate_scripts(script_paths)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    all_warnings: list[str] = []
    master_entries: list[dict[str, Any]] = []
    ue_sound_waves: list[dict[str, Any]] = []
    ue_new_waves_sound_waves: list[dict[str, Any]] = []
    emit_for_set = set(args.emit_ue_manifest_for or [])

    for spath in script_paths:
        script_data = json.loads(spath.read_text(encoding="utf-8"))
        wave = script_data.get("wave") or spath.stem
        if args.wave and wave != args.wave:
            continue

        pause_sec = float(script_data.get("interSegmentPauseSec", args.pause_sec))
        batch_manifest = MANIFESTS_DIR / f"{wave}_batch.json"
        segments_dir = args.segments_dir or (SEGMENTS_ROOT / wave)

        batch_lines = build_batch_manifest(script_data, batch_manifest)
        print(f"[{wave}] Prepared {len(batch_lines)} Master Aldric segments -> {batch_manifest}")

        if args.validate_only:
            continue

        should_synth = (
            bool(batch_lines)
            and not args.skip_synth
            and (not args.synth_wave or args.synth_wave == wave)
        )
        if should_synth:
            manifest_out_path = run_voice_studio_batch(batch_manifest, segments_dir)
        else:
            manifest_out_path = segments_dir / "manifest_out.json"

        if args.synth_only:
            continue

        seg_records = load_segment_records(manifest_out_path) if (batch_lines and manifest_out_path.exists()) else {}

        for msg in script_data.get("messages", []):
            asset_name = msg["assetName"]
            audio_mode = msg["audioMode"]

            if audio_mode == "subtitle_only":
                subs_out = []
                max_ts = 0.0
                for seg in msg["subtitles"]:
                    ts = float(seg["fixedTimeStamp"])
                    max_ts = max(max_ts, ts)
                    subs_out.append({
                        "index": int(seg["index"]),
                        "sender": seg["sender"],
                        "text": seg["text"],
                        "timeStamp": round(ts, 4),
                        "audioOffsetSec": round(ts, 4),
                        "durationSec": 0.0,
                    })
                master_entries.append({
                    "wave": wave,
                    "assetName": asset_name,
                    "ueObjectPath": msg["ueObjectPath"],
                    "category": msg["category"],
                    "audioMode": "subtitle_only",
                    "title": msg["title"],
                    "message": msg["message"],
                    "wavPath": "",
                    "ueSoundWavePath": "",
                    "totalDurationSec": round(max_ts, 4),
                    "subtitles": subs_out,
                })
                continue

            if audio_mode == "fixed_timeline":
                placements: list[tuple[float, float | None, Path, bool]] = []
                subs_out = []
                subtitles_list = msg["subtitles"]
                timeline_lead_in_sec = 6.0 if asset_name == "MSG_IntroSequence" else 0.0
                max_ts = 0.0
                for idx_in_msg, seg in enumerate(subtitles_list):
                    ts = float(seg["fixedTimeStamp"])
                    max_ts = max(max_ts, ts)
                    sender = seg["sender"]
                    text = seg["text"]
                    if sender != "master" or not text.strip():
                        subs_out.append({
                            "index": int(seg["index"]),
                            "sender": sender,
                            "text": text,
                            "timeStamp": round(ts, 4),
                            "audioOffsetSec": round(ts + timeline_lead_in_sec, 4),
                            "durationSec": 0.0,
                        })
                        continue

                    sid = segment_id(asset_name, int(seg["index"]))
                    rec = seg_records.get(sid)
                    wav_file = Path(rec["file"]) if rec and rec.get("file") else (segments_dir / f"{sid}.wav")
                    if not wav_file.exists():
                        raise RuntimeError(f"Missing segment WAV for {sid}: {wav_file}")
                    metrics, warns = verify_wav_metrics(wav_file, text)
                    all_warnings.extend(warns)
                    seg_dur = metrics["duration_sec"]

                    next_seg = subtitles_list[idx_in_msg + 1] if (idx_in_msg + 1 < len(subtitles_list)) else None
                    next_slot_sec = float(next_seg["fixedTimeStamp"]) if next_seg is not None else None
                    hard_cut = bool(next_seg is not None and next_seg.get("sender") == "alien")
                    placements.append(
                        (
                            ts + timeline_lead_in_sec,
                            (next_slot_sec + timeline_lead_in_sec) if next_slot_sec is not None else None,
                            wav_file,
                            hard_cut,
                        )
                    )

                    subs_out.append({
                        "index": int(seg["index"]),
                        "sender": sender,
                        "text": text,
                        "timeStamp": round(ts, 4),
                        "audioOffsetSec": round(ts + timeline_lead_in_sec, 4),
                        "durationSec": round(seg_dur, 4),
                        "segmentFile": str(wav_file.relative_to(REPO_ROOT)),
                    })

                final_wav_name = f"VO_{asset_name}"
                final_wav_path = WAV_FINAL_DIR / f"{final_wav_name}.wav"
                min_total = max_ts + timeline_lead_in_sec + (1.0 if asset_name == "MSG_IntroSequence" else 0.0)
                mix_bed_fn = render_intro_soundscape if asset_name == "MSG_IntroSequence" else None
                total_dur, tl_warns = stitch_fixed_timeline_wav(
                    placements,
                    final_wav_path,
                    min_total_sec=min_total,
                    mix_bed_fn=mix_bed_fn,
                )
                all_warnings.extend(tl_warns)
                ue_sw_path = f"/FantisFactoryMedia/Audio/VO/{final_wav_name}.{final_wav_name}"

                master_entries.append({
                    "wave": wave,
                    "assetName": asset_name,
                    "ueObjectPath": msg["ueObjectPath"],
                    "category": msg["category"],
                    "audioMode": "fixed_timeline",
                    "title": msg["title"],
                    "message": msg["message"],
                    "wavPath": str(final_wav_path.relative_to(REPO_ROOT)),
                    "ueSoundWavePath": ue_sw_path,
                    "totalDurationSec": round(total_dur, 4),
                    "subtitles": subs_out,
                })
                sw_entry = {
                    "name": final_wav_name,
                    "dest_folder": "/FantisFactoryMedia/Audio/VO",
                    "wav": str(final_wav_path.relative_to(REPO_ROOT)),
                    "compression_quality": 50,
                }
                ue_sound_waves.append(sw_entry)
                if wave in emit_for_set:
                    ue_new_waves_sound_waves.append(sw_entry)
                continue

            if audio_mode == "mixed_alien_preserve":
                subtitles_list = msg["subtitles"]
                master_plan: list[tuple[str, Path | None, float]] = []
                master_seg_indices: list[int] = []
                master_files: dict[int, Path] = {}

                for seg in subtitles_list:
                    seg_idx = int(seg["index"])
                    if seg["sender"] == "master":
                        sid = segment_id(asset_name, seg_idx)
                        rec = seg_records.get(sid)
                        wav_file = Path(rec["file"]) if rec and rec.get("file") else (segments_dir / f"{sid}.wav")
                        if not wav_file.exists():
                            raise RuntimeError(f"Missing segment WAV for {sid}: {wav_file}")
                        metrics, warns = verify_wav_metrics(wav_file, seg["text"])
                        all_warnings.extend(warns)
                        master_plan.append(("master", wav_file, 0.0))
                        master_seg_indices.append(seg_idx)
                        master_files[seg_idx] = wav_file

                if not master_plan:
                    raise RuntimeError(f"{asset_name}: mixed_alien_preserve requires at least 1 master segment")

                final_wav_name = f"VO_{asset_name}"
                final_wav_path = WAV_FINAL_DIR / f"{final_wav_name}.wav"
                total_dur, offsets_and_durs = stitch_segmented_message_wav(
                    master_plan,
                    final_wav_path,
                    pause_sec=0.40,
                )
                master_timing_by_idx = {
                    seg_idx: off_dur
                    for seg_idx, off_dur in zip(master_seg_indices, offsets_and_durs)
                }

                subs_out = []
                for idx_in_msg, seg in enumerate(subtitles_list):
                    seg_idx = int(seg["index"])
                    v_ts = float(seg["vanillaTimeStamp"])
                    next_seg = subtitles_list[idx_in_msg + 1] if (idx_in_msg + 1 < len(subtitles_list)) else None
                    next_v_ts = float(next_seg["vanillaTimeStamp"]) if next_seg is not None else None
                    sender = seg["sender"]

                    if sender == "master":
                        m_off, m_dur = master_timing_by_idx[seg_idx]
                        subs_out.append({
                            "index": seg_idx,
                            "sender": sender,
                            "text": seg["text"],
                            "timeStamp": round(v_ts, 4),
                            "audioOffsetSec": round(m_off, 4),
                            "durationSec": round(m_dur, 4),
                            "segmentFile": str(master_files[seg_idx].relative_to(REPO_ROOT)),
                        })
                    elif sender == "alien":
                        a_dur = max(0.20, next_v_ts - v_ts) if next_v_ts is not None else 0.0
                        subs_out.append({
                            "index": seg_idx,
                            "sender": sender,
                            "text": seg["text"],
                            "timeStamp": round(v_ts, 4),
                            "audioOffsetSec": round(v_ts, 4),
                            "durationSec": round(a_dur, 4),
                        })
                    else:
                        p_dur = max(0.25, next_v_ts - v_ts) if next_v_ts is not None else 0.50
                        subs_out.append({
                            "index": seg_idx,
                            "sender": sender,
                            "text": seg["text"],
                            "timeStamp": round(v_ts, 4),
                            "audioOffsetSec": 0.0,
                            "durationSec": round(p_dur, 4),
                        })

                ue_sw_path = f"/FantisFactoryMedia/Audio/VO/{final_wav_name}.{final_wav_name}"
                master_entries.append({
                    "wave": wave,
                    "assetName": asset_name,
                    "ueObjectPath": msg["ueObjectPath"],
                    "category": msg["category"],
                    "audioMode": "mixed_alien_preserve",
                    "title": msg["title"],
                    "message": msg["message"],
                    "wavPath": str(final_wav_path.relative_to(REPO_ROOT)),
                    "ueSoundWavePath": ue_sw_path,
                    "totalDurationSec": round(total_dur, 4),
                    "subtitles": subs_out,
                })
                sw_entry = {
                    "name": final_wav_name,
                    "dest_folder": "/FantisFactoryMedia/Audio/VO",
                    "wav": str(final_wav_path.relative_to(REPO_ROOT)),
                    "compression_quality": 50,
                }
                ue_sound_waves.append(sw_entry)
                if wave in emit_for_set:
                    ue_new_waves_sound_waves.append(sw_entry)
                continue

            # custom_full message
            seg_plan: list[tuple[str, Path | None, float]] = []
            seg_wavs_by_idx: dict[int, Path] = {}
            for seg in msg["subtitles"]:
                seg_idx = int(seg["index"])
                sender = seg["sender"]
                if sender == "pause":
                    seg_plan.append(("pause", None, 0.50))
                elif sender == "master":
                    sid = segment_id(asset_name, seg_idx)
                    rec = seg_records.get(sid)
                    wav_file = Path(rec["file"]) if rec and rec.get("file") else (segments_dir / f"{sid}.wav")
                    if not wav_file.exists():
                        raise RuntimeError(f"Missing segment WAV for {sid}: {wav_file}")
                    _, warns = verify_wav_metrics(wav_file, seg["text"])
                    all_warnings.extend(warns)
                    seg_plan.append(("master", wav_file, 0.0))
                    seg_wavs_by_idx[seg_idx] = wav_file
                else:
                    raise RuntimeError(f"{asset_name}: custom_full does not support sender '{sender}'")

            final_wav_name = f"VO_{asset_name}"
            final_wav_path = WAV_FINAL_DIR / f"{final_wav_name}.wav"
            total_dur, offsets_and_durs = stitch_segmented_message_wav(seg_plan, final_wav_path, pause_sec)

            subs_out = []
            for seg, (off_sec, seg_dur) in zip(msg["subtitles"], offsets_and_durs):
                seg_idx = int(seg["index"])
                entry_sub: dict[str, Any] = {
                    "index": seg_idx,
                    "sender": seg["sender"],
                    "text": seg["text"],
                    "timeStamp": round(off_sec, 4),
                    "audioOffsetSec": round(off_sec, 4),
                    "durationSec": round(seg_dur, 4),
                }
                if seg_idx in seg_wavs_by_idx:
                    entry_sub["segmentFile"] = str(seg_wavs_by_idx[seg_idx].relative_to(REPO_ROOT))
                subs_out.append(entry_sub)

            ue_sw_path = f"/FantisFactoryMedia/Audio/VO/{final_wav_name}.{final_wav_name}"
            master_entries.append({
                "wave": wave,
                "assetName": asset_name,
                "ueObjectPath": msg["ueObjectPath"],
                "category": msg["category"],
                "audioMode": "custom_full",
                "title": msg["title"],
                "message": msg["message"],
                "wavPath": str(final_wav_path.relative_to(REPO_ROOT)),
                "ueSoundWavePath": ue_sw_path,
                "totalDurationSec": round(total_dur, 4),
                "subtitles": subs_out,
            })
            sw_entry = {
                "name": final_wav_name,
                "dest_folder": "/FantisFactoryMedia/Audio/VO",
                "wav": str(final_wav_path.relative_to(REPO_ROOT)),
                "compression_quality": 50,
            }
            ue_sound_waves.append(sw_entry)
            if wave in emit_for_set:
                ue_new_waves_sound_waves.append(sw_entry)

    if args.validate_only:
        print("Validation & batch manifest dry-run complete.")
        return 0
    if args.synth_only:
        print("Batch TTS synthesis complete (--synth-only).")
        return 0

    MASTER_MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MASTER_MANIFEST_PATH.write_text(
        json.dumps(
            {
                "masterName": "Master Aldric",
                "voice": args.voice,
                "engine": args.engine,
                "fx": "clean",
                "messageCount": len(master_entries),
                "voicedCount": len(ue_sound_waves),
                "warnings": all_warnings,
                "messages": master_entries,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    UE_IMPORT_MANIFEST_PATH.write_text(
        json.dumps({"save_dirs": ["/FantisFactoryMedia/Audio/VO"], "sound_waves": ue_sound_waves}, indent=2, ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )
    if emit_for_set:
        UE_IMPORT_NEW_WAVES_MANIFEST_PATH.write_text(
            json.dumps(
                {"save_dirs": ["/FantisFactoryMedia/Audio/VO"], "sound_waves": ue_new_waves_sound_waves},
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        print(
            f"Wrote incremental UE import manifest ({len(ue_new_waves_sound_waves)} WAVs) -> "
            f"{UE_IMPORT_NEW_WAVES_MANIFEST_PATH}"
        )

    emit_generated_inl(master_entries, GENERATED_INL_PATH)

    print(f"Wrote master VO manifest ({len(master_entries)} msgs, {len(ue_sound_waves)} voiced WAVs) -> {MASTER_MANIFEST_PATH}")
    print(f"Wrote UE import manifest -> {UE_IMPORT_MANIFEST_PATH}")
    print(f"Wrote C++ table -> {GENERATED_INL_PATH}")
    if all_warnings:
        print(f"WARNINGS ({len(all_warnings)}):")
        for w in all_warnings:
            print(f"  - {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
