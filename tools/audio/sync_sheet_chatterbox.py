#!/usr/bin/env python3
"""Validate and synthesize Master Aldric voiceover lines from Segments_1505 CSV."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any
import wave

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_CSV = REPO_ROOT / "docs" / "narrative" / "segments_1505_sheet.csv"
SMOKE_DIR = REPO_ROOT / "assets" / "audio" / "ada_vo" / "smoke_rsc_baritone"
FULL_DIR = REPO_ROOT / "assets" / "audio" / "ada_vo" / "segments_rsc_baritone"
SCRIPTS_DIR = REPO_ROOT / "docs" / "narrative" / "scripts"
CATALOG_PATH = REPO_ROOT / "docs" / "narrative" / "vanilla_ada_catalog.json"

OFFICIAL_TAGS = (
    "[sigh]",
    "[shush]",
    "[chuckle]",
    "[clear throat]",
    "[gasp]",
    "[sniff]",
    "[cough]",
    "[laugh]",
    "[groan]",
)
OFFICIAL_TAG_SET = set(OFFICIAL_TAGS)
SMOKE_ROW_TAGS = {
    43: "[sigh]",
    63: "[shush]",
    87: "[chuckle]",
    101: "[clear throat]",
    150: "[gasp]",
    201: "[sniff]",
    244: "[cough]",
    276: "[laugh]",
    815: "[groan]",
}
EXPECTED_HEADERS = {
    2: "Asset ID",
    3: "Seg #",
    4: "Speaker",
    8: "New Arrogant Archmage Line",
    10: "Chatterbox_TTS_Line",
}
EXPECTED_SPEAKERS = {"Aldric": 1352, "Aliens (Keep)": 132, "Pause": 21}
EXPECTED_TOTAL_ROWS = 1505
SENTINEL_KEYS = {("MSG_IntroSequence", 40), ("MSG_OutroSequence", 28)}
SENTINEL_TEXT = "SIGNALS END OF SUBTITLE. DO NOT REMOVE."
BRACKET_RE = re.compile(r"\[[^\]]+\]")


def probe_wav_header(wav_path: Path) -> dict[str, Any]:
    """Read WAV container format metrics directly via Python's wave module."""
    with wave.open(str(wav_path), "rb") as wf:
        channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        sample_rate = wf.getframerate()
        frames = wf.getnframes()
    duration_sec = frames / float(sample_rate) if sample_rate > 0 else 0.0
    return {
        "channels": channels,
        "sampwidth": sampwidth,
        "sample_rate": sample_rate,
        "frames": frames,
        "duration_sec": duration_sec,
    }


def is_valid_existing_wav(wav_path: Path) -> bool:
    """Return True if wav_path exists cleanly on disk with valid 48 kHz mono 16-bit PCM > 0.15s."""
    if not wav_path.exists() or wav_path.stat().st_size <= 44:
        return False
    try:
        m = probe_wav_header(wav_path)
    except (wave.Error, EOFError, OSError):
        return False
    return (
        m["channels"] == 1
        and m["sampwidth"] == 2
        and m["sample_rate"] == 48000
        and m["duration_sec"] > 0.15
    )


def slugify_tag(tag: str) -> str:
    """Convert a bracketed paralinguistic tag into a safe filename slug."""
    return tag.strip("[]").strip().replace(" ", "_")


def segment_filename(asset_id: str, seg_num: int) -> str:
    """Return canonical per-segment WAV filename matching Asset ID + Seg #."""
    return f"{asset_id}__seg{seg_num:02d}.wav"


def parse_and_validate_csv(csv_path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Parse Segments_1505 CSV, enforce column/tag/sentinel invariants, and return rows + summary."""
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        raw_rows = list(csv.reader(fh))

    if len(raw_rows) < 2:
        raise ValueError(f"{csv_path}: expected header + data rows, found {len(raw_rows)} row(s)")

    header = raw_rows[0]
    for col_idx, expected_name in EXPECTED_HEADERS.items():
        actual = header[col_idx] if col_idx < len(header) else "<missing>"
        if actual != expected_name:
            raise ValueError(
                f"{csv_path}: column index {col_idx} header mismatch: expected {expected_name!r}, got {actual!r}"
            )

    rows: list[dict[str, Any]] = []
    speaker_counts: Counter[str] = Counter()
    tag_counts: Counter[str] = Counter()
    tagged_line_count = 0
    seen_keys: set[tuple[str, int]] = set()
    found_sentinels: set[tuple[str, int]] = set()
    errors: list[str] = []

    for data_idx, raw in enumerate(raw_rows[1:]):
        sheet_row = data_idx + 2
        padded = raw + [""] * max(0, 11 - len(raw))
        asset_id = padded[2].strip()
        seg_str = padded[3].strip()
        speaker = padded[4].strip()
        new_line = padded[8].strip()
        tts_line = padded[10].strip()

        if not asset_id:
            errors.append(f"Row {sheet_row}: empty Asset ID")
            continue
        try:
            seg_num = int(seg_str)
        except ValueError:
            errors.append(f"Row {sheet_row}: non-integer Seg # {seg_str!r}")
            continue

        join_key = (asset_id, seg_num)
        if join_key in seen_keys:
            errors.append(f"Row {sheet_row}: duplicate join key {join_key}")
        seen_keys.add(join_key)

        if speaker not in EXPECTED_SPEAKERS:
            errors.append(f"Row {sheet_row} ({asset_id}#{seg_num}): unexpected Speaker {speaker!r}")
        speaker_counts[speaker] += 1

        if join_key in SENTINEL_KEYS:
            if speaker != "Pause":
                errors.append(f"Row {sheet_row} ({asset_id}#{seg_num}): sentinel must have Speaker='Pause', got {speaker!r}")
            if not any(SENTINEL_TEXT in cell for cell in padded):
                errors.append(f"Row {sheet_row} ({asset_id}#{seg_num}): missing sentinel marker text {SENTINEL_TEXT!r}")
            found_sentinels.add(join_key)

        if speaker == "Aldric":
            if not new_line:
                errors.append(f"Row {sheet_row} ({asset_id}#{seg_num}): empty Col I (New Arrogant Archmage Line)")
            if not tts_line:
                errors.append(f"Row {sheet_row} ({asset_id}#{seg_num}): empty Col K (Chatterbox_TTS_Line)")

            col_i_tags = BRACKET_RE.findall(new_line)
            if col_i_tags:
                errors.append(f"Row {sheet_row} ({asset_id}#{seg_num}): unexpected bracket token(s) in Col I: {col_i_tags}")

            col_k_tags = BRACKET_RE.findall(tts_line)
            if col_k_tags:
                tagged_line_count += 1
                for tok in col_k_tags:
                    if tok not in OFFICIAL_TAG_SET:
                        errors.append(f"Row {sheet_row} ({asset_id}#{seg_num}): invalid tag {tok!r} in Col K")
                    else:
                        tag_counts[tok] += 1

        rows.append({
            "sheet_row": sheet_row,
            "wave": padded[0].strip(),
            "category": padded[1].strip(),
            "asset_id": asset_id,
            "seg_num": seg_num,
            "speaker": speaker,
            "trigger_event": padded[5].strip(),
            "new_line": new_line,
            "tts_line": tts_line,
        })

    if len(rows) != EXPECTED_TOTAL_ROWS:
        errors.append(f"Row count mismatch: expected {EXPECTED_TOTAL_ROWS}, got {len(rows)}")
    for spk, expected_cnt in EXPECTED_SPEAKERS.items():
        if speaker_counts[spk] != expected_cnt:
            errors.append(f"Speaker {spk!r} count mismatch: expected {expected_cnt}, got {speaker_counts[spk]}")
    if found_sentinels != SENTINEL_KEYS:
        errors.append(f"Missing sentinel row(s): {sorted(SENTINEL_KEYS - found_sentinels)}")

    if errors:
        preview = "\n  - ".join(errors[:25])
        suffix = f"\n  ... ({len(errors) - 25} more)" if len(errors) > 25 else ""
        raise ValueError(f"Segments_1505 validation failed ({len(errors)} error(s)):\n  - {preview}{suffix}")

    summary = {
        "total_rows": len(rows),
        "speakers": dict(speaker_counts),
        "unique_keys": len(seen_keys),
        "tagged_lines": tagged_line_count,
        "tag_counts": {tag: tag_counts[tag] for tag in OFFICIAL_TAGS},
        "sentinels_verified": sorted(f"{a}#{s}" for a, s in found_sentinels),
    }
    return rows, summary


def build_line_entry(
    row: dict[str, Any],
    out_filename: str,
    voice: str,
    engine: str,
    fx: str,
    temperature: float,
    top_p: float,
    repetition_penalty: float,
    seed: int,
) -> dict[str, Any]:
    """Build a single Voice Studio batch manifest row dictionary."""
    return {
        "id": Path(out_filename).stem,
        "text": row["tts_line"],
        "voice": voice,
        "engine": engine,
        "fx": fx,
        "temperature": temperature,
        "top_p": top_p,
        "repetition_penalty": repetition_penalty,
        "seed": seed,
        "out": out_filename,
    }


def invoke_voice_studio_batch(
    manifest_path: Path,
    out_dir: Path,
    voice: str,
    engine: str,
    fx: str,
    skip_existing: bool,
) -> Path:
    """Invoke `voice-studio batch` for a prepared manifest JSON."""
    cmd = [
        "voice-studio",
        "batch",
        "--manifest",
        str(manifest_path),
        "--out-dir",
        str(out_dir),
        "--default-voice",
        voice,
        "--default-engine",
        engine,
        "--default-fx",
        fx,
    ]
    if skip_existing:
        cmd.append("--skip-existing")

    print("Running:", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    manifest_out = out_dir / "manifest_out.json"
    if not manifest_out.exists():
        raise RuntimeError(f"Expected manifest_out.json missing at {manifest_out}")
    return manifest_out


def select_smoke_rows(rows: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    """Select the 9 specified sheet rows and verify Speaker == Aldric and expected tag."""
    by_sheet_row = {r["sheet_row"]: r for r in rows}
    selected: list[tuple[str, dict[str, Any]]] = []
    for row_num, expected_tag in SMOKE_ROW_TAGS.items():
        row = by_sheet_row.get(row_num)
        if row is None:
            raise ValueError(f"Smoke row {row_num} not found in CSV")
        if row["speaker"] != "Aldric":
            raise ValueError(f"Smoke row {row_num} has Speaker={row['speaker']!r}, expected 'Aldric'")
        if expected_tag not in row["tts_line"]:
            raise ValueError(
                f"Smoke row {row_num} ({row['asset_id']}#{row['seg_num']}) missing expected tag {expected_tag!r}: {row['tts_line']!r}"
            )
        selected.append((expected_tag, row))
    return selected


def run_chunked_full_synthesis(
    aldric_rows: list[dict[str, Any]],
    out_dir: Path,
    voice: str,
    engine: str,
    fx: str,
    temperature: float,
    top_p: float,
    repetition_penalty: float,
    seed: int,
    chunk_size: int,
    skip_existing: bool,
) -> tuple[Path, Path]:
    """Run resumable chunked batch synthesis and generate consolidated manifest_out + QA report."""
    out_dir.mkdir(parents=True, exist_ok=True)
    chunks_dir = out_dir / "_chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)

    all_lines = [
        build_line_entry(
            row=row,
            out_filename=segment_filename(row["asset_id"], row["seg_num"]),
            voice=voice,
            engine=engine,
            fx=fx,
            temperature=temperature,
            top_p=top_p,
            repetition_penalty=repetition_penalty,
            seed=seed,
        )
        for row in aldric_rows
    ]
    master_manifest = out_dir / "manifest.json"
    master_manifest.write_text(json.dumps({"lines": all_lines}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    total = len(all_lines)
    chunks = [all_lines[i : i + chunk_size] for i in range(0, total, chunk_size)]
    num_chunks = len(chunks)

    for chunk_idx, chunk_lines in enumerate(chunks, start=1):
        pending_in_chunk = [
            line for line in chunk_lines
            if not (skip_existing and is_valid_existing_wav(out_dir / line["out"]))
        ]
        if pending_in_chunk:
            chunk_manifest = chunks_dir / f"chunk_{chunk_idx:02d}_manifest.json"
            chunk_manifest.write_text(
                json.dumps({"lines": chunk_lines}, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            print(
                f"[chunk {chunk_idx}/{num_chunks}] synthesizing {len(pending_in_chunk)}/{len(chunk_lines)} lines...",
                flush=True,
            )
            invoke_voice_studio_batch(
                manifest_path=chunk_manifest,
                out_dir=out_dir,
                voice=voice,
                engine=engine,
                fx=fx,
                skip_existing=skip_existing,
            )
        else:
            print(
                f"[chunk {chunk_idx}/{num_chunks}] all {len(chunk_lines)} WAVs already valid on disk — skipped.",
                flush=True,
            )

        present = sum(1 for line in all_lines if (out_dir / line["out"]).exists())
        print(f"[chunk {chunk_idx}/{num_chunks}] completed (total WAVs present: {present}/{total})", flush=True)

    manifest_entries: list[dict[str, Any]] = []
    missing_files: list[str] = []
    format_errors: list[dict[str, Any]] = []
    speech_rate_anomalies: list[dict[str, Any]] = []
    total_audio_sec = 0.0

    for row, line in zip(aldric_rows, all_lines):
        wav_path = out_dir / line["out"]
        if not wav_path.exists():
            missing_files.append(line["out"])
            continue

        metrics = probe_wav_header(wav_path)
        dur = metrics["duration_sec"]
        total_audio_sec += dur

        if (
            metrics["channels"] != 1
            or metrics["sampwidth"] != 2
            or metrics["sample_rate"] != 48000
            or dur <= 0.15
        ):
            format_errors.append({
                "id": line["id"],
                "file": str(wav_path),
                "sheet_row": row["sheet_row"],
                **metrics,
            })

        words = len(row["new_line"].split())
        wps = words / dur if dur > 0 else 0.0
        if (words >= 4 and (wps < 0.85 or wps > 5.5)) or dur > 25.0:
            speech_rate_anomalies.append({
                "id": line["id"],
                "sheet_row": row["sheet_row"],
                "words": words,
                "duration_sec": round(dur, 4),
                "wps": round(wps, 3),
                "subtitle_text": row["new_line"],
                "tts_text": row["tts_line"],
            })

        manifest_entries.append({
            "id": line["id"],
            "asset_id": row["asset_id"],
            "seg_num": row["seg_num"],
            "sheet_row": row["sheet_row"],
            "subtitle_text": row["new_line"],
            "tts_text": row["tts_line"],
            "file": str(wav_path),
            "duration_sec": round(dur, 4),
            "sample_rate": metrics["sample_rate"],
            "channels": metrics["channels"],
            "engine": engine,
            "voice": voice,
            "fx": fx,
        })

    manifest_out_path = out_dir / "manifest_out.json"
    manifest_out_path.write_text(
        json.dumps({"lines": manifest_entries}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    qa_report = {
        "total_expected": total,
        "valid_wav_count": len(manifest_entries) - len(format_errors),
        "missing_count": len(missing_files),
        "format_error_count": len(format_errors),
        "speech_rate_anomaly_count": len(speech_rate_anomalies),
        "total_audio_sec": round(total_audio_sec, 2),
        "total_audio_min": round(total_audio_sec / 60.0, 2),
        "sampling": {
            "voice": voice,
            "engine": engine,
            "fx": fx,
            "temperature": temperature,
            "top_p": top_p,
            "repetition_penalty": repetition_penalty,
            "seed": seed,
        },
        "missing_files": missing_files,
        "format_errors": format_errors,
        "speech_rate_anomalies": speech_rate_anomalies,
    }
    qa_report_path = out_dir / "qa_report.json"
    qa_report_path.write_text(json.dumps(qa_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"Full audit: {qa_report['valid_wav_count']}/{total} valid WAVs, "
        f"{len(missing_files)} missing, {len(format_errors)} format errors, "
        f"{len(speech_rate_anomalies)} speech-rate anomalies, "
        f"total audio {qa_report['total_audio_min']:.2f} min.",
        flush=True,
    )
    if missing_files or format_errors:
        raise RuntimeError(
            f"QA failure: {len(missing_files)} missing WAV(s), {len(format_errors)} format error(s). See {qa_report_path}"
        )
    return manifest_out_path, qa_report_path


def load_cutscene_timelines() -> dict[str, list[dict[str, Any]]]:
    """Load fixed_timeline subtitle schedules for MSG_IntroSequence and MSG_OutroSequence."""
    targets: dict[str, list[dict[str, Any]]] = {}
    for spath in sorted(SCRIPTS_DIR.glob("*.json")):
        data = json.loads(spath.read_text(encoding="utf-8"))
        for msg in data.get("messages", []):
            name = msg.get("assetName")
            if name in ("MSG_IntroSequence", "MSG_OutroSequence"):
                targets[name] = msg.get("subtitles", [])

    if len(targets) < 2 and CATALOG_PATH.exists():
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        for msg in cat.get("messages", []):
            name = msg.get("assetName")
            if name in ("MSG_IntroSequence", "MSG_OutroSequence") and name not in targets:
                targets[name] = [
                    {
                        "index": int(s["index"]),
                        "sender": "pause" if not str(s.get("subtitle") or "").strip() else "master",
                        "fixedTimeStamp": float(s.get("timeStamp", 0.0)),
                    }
                    for s in msg.get("subtitles", [])
                ]
    return targets


def check_cutscenes(segments_dir: Path, rows: list[dict[str, Any]]) -> int:
    """Compare generated WAV durations against vanilla fixed_timeline subtitle windows and write JSON report."""
    timelines = load_cutscene_timelines()
    row_by_key = {(r["asset_id"], r["seg_num"]): r for r in rows}
    report: dict[str, Any] = {"segments_dir": str(segments_dir), "cutscenes": {}}

    for asset_name in ("MSG_IntroSequence", "MSG_OutroSequence"):
        subs = timelines.get(asset_name)
        if not subs:
            print(f"WARNING: Timeline missing for {asset_name}", file=sys.stderr)
            continue

        print(f"\n=== Cutscene Timing Check: {asset_name} ({len(subs)} segments) ===", flush=True)
        entries: list[dict[str, Any]] = []
        window_overruns: list[dict[str, Any]] = []
        tight_overruns: list[dict[str, Any]] = []
        missing_wavs: list[str] = []

        for i, seg in enumerate(subs):
            idx = int(seg["index"])
            row = row_by_key.get((asset_name, idx))
            if not row or row["speaker"] != "Aldric":
                continue

            ts = float(seg["fixedTimeStamp"])
            next_seg = subs[i + 1] if i + 1 < len(subs) else None
            next_ts = float(next_seg["fixedTimeStamp"]) if next_seg is not None else None
            hard_cut = bool(next_seg is not None and next_seg.get("sender") == "alien")
            margin = 0.02 if hard_cut else 0.08
            window = (next_ts - ts) if next_ts is not None else None
            budget = max(0.05, window - margin) if window is not None else None

            wav_path = segments_dir / segment_filename(asset_name, idx)
            if not wav_path.exists():
                missing_wavs.append(wav_path.name)
                print(f"  seg {idx:02d} @ {ts:6.2f}s | MISSING WAV: {wav_path.name}", flush=True)
                continue

            dur = probe_wav_header(wav_path)["duration_sec"]
            is_countdown = asset_name == "MSG_OutroSequence" and 21 <= idx <= 26
            delta_vs_window = round(dur - window, 4) if window is not None else None
            delta_vs_budget = round(dur - budget, 4) if budget is not None else None

            status = "OK"
            if window is not None and budget is not None:
                if dur > window:
                    status = "OVERRUN"
                elif dur > budget:
                    status = "TIGHT"

            entry = {
                "seg_num": idx,
                "sheet_row": row["sheet_row"],
                "countdown_tick": is_countdown,
                "ts": round(ts, 4),
                "next_ts": round(next_ts, 4) if next_ts is not None else None,
                "window_sec": round(window, 4) if window is not None else None,
                "budget_sec": round(budget, 4) if budget is not None else None,
                "wav_duration_sec": round(dur, 4),
                "delta_vs_window_sec": delta_vs_window,
                "delta_vs_budget_sec": delta_vs_budget,
                "atempo_factor_needed": round(dur / budget, 3) if (budget and dur > budget) else 1.0,
                "status": status,
                "wav": str(wav_path),
                "subtitle_text": row["new_line"],
                "tts_text": row["tts_line"],
            }
            entries.append(entry)
            if status == "OVERRUN":
                window_overruns.append(entry)
            elif status == "TIGHT":
                tight_overruns.append(entry)

            tag = " [COUNTDOWN]" if is_countdown else ""
            if window is not None and budget is not None:
                mark = (
                    f"OVERRUN (+{dur - window:.2f}s vs {window:.2f}s win, {dur / budget:.2f}x atempo)"
                    if status == "OVERRUN"
                    else (
                        f"TIGHT (+{dur - budget:.2f}s over {budget:.2f}s budget)"
                        if status == "TIGHT"
                        else f"OK ({window - dur:.2f}s headroom)"
                    )
                )
                print(
                    f"  seg {idx:02d}{tag} | {ts:6.2f}s->{next_ts:6.2f}s (win={window:5.2f}s) "
                    f"| wav={dur:5.2f}s | {mark} | {row['tts_line'][:65]}",
                    flush=True,
                )
            else:
                print(
                    f"  seg {idx:02d} | {ts:6.2f}s->end | wav={dur:5.2f}s | OK | {row['tts_line'][:65]}",
                    flush=True,
                )

        if asset_name == "MSG_OutroSequence":
            print("\n  --- MSG_OutroSequence Segments 21-26 (Countdown Ticks) Summary ---", flush=True)
            for e in entries:
                if e["countdown_tick"]:
                    print(
                        f"    seg {e['seg_num']:02d} | win={e['window_sec']:.2f}s | wav={e['wav_duration_sec']:.2f}s "
                        f"| delta={e['delta_vs_window_sec']:+.2f}s | status={e['status']} | {e['tts_text']}",
                        flush=True,
                    )

        report["cutscenes"][asset_name] = {
            "checked_segments": len(entries),
            "missing_count": len(missing_wavs),
            "window_overrun_count": len(window_overruns),
            "tight_budget_count": len(tight_overruns),
            "missing_wavs": missing_wavs,
            "entries": entries,
        }
        print(
            f"Summary [{asset_name}]: {len(entries)} Aldric segments checked, "
            f"{len(window_overruns)} window overruns, {len(tight_overruns)} tight-budget warnings, "
            f"{len(missing_wavs)} missing.",
            flush=True,
        )

    out_report = segments_dir / "cutscene_duration_report.json"
    out_report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nWrote cutscene duration report -> {out_report}", flush=True)
    return 0


def sync_scripts_from_csv(rows: list[dict[str, Any]]) -> int:
    """Sync Column I clean subtitles into docs/narrative/scripts/*.json without touching Alien or Pause entries."""
    row_by_key = {(r["asset_id"], r["seg_num"]): r for r in rows}
    script_paths = sorted(SCRIPTS_DIR.glob("*.json"))
    if not script_paths:
        raise RuntimeError(f"No script JSON files found under {SCRIPTS_DIR}")

    total_messages = 0
    synced_master_segments = 0
    seen_master_keys: set[tuple[str, int]] = set()

    for spath in script_paths:
        data = json.loads(spath.read_text(encoding="utf-8"))
        file_master_count = 0
        for msg in data.get("messages", []):
            asset_name = msg["assetName"]
            audio_mode = msg.get("audioMode", "")
            subtitles = msg.get("subtitles", [])

            for seg in subtitles:
                k = (asset_name, int(seg["index"]))
                row = row_by_key.get(k)
                if row is None:
                    raise KeyError(f"{spath.name}: key {k} missing from CSV")

                sender = seg.get("sender")
                if sender == "master":
                    if row["speaker"] != "Aldric":
                        raise ValueError(f"{spath.name}: {k} sender='master' but CSV Speaker={row['speaker']!r}")
                    seg["text"] = row["new_line"]
                    synced_master_segments += 1
                    file_master_count += 1
                    seen_master_keys.add(k)

            if audio_mode == "fixed_timeline" or not str(msg.get("message", "")).strip():
                msg["message"] = ""
            elif audio_mode == "mixed_alien_preserve":
                parts: list[str] = []
                for seg in subtitles:
                    txt = str(seg.get("text", "")).strip()
                    if not txt:
                        continue
                    prefix = "Master Aldric: " if seg.get("sender") == "master" else "Eldritch Voice: "
                    parts.append(f"{prefix}{txt}")
                msg["message"] = "\n\n".join(parts)
            else:
                msg["message"] = " ".join(
                    str(seg.get("text", "")).strip()
                    for seg in subtitles
                    if str(seg.get("text", "")).strip()
                )
            total_messages += 1

        spath.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Synced {spath.name}: {len(data.get('messages', []))} messages, {file_master_count} Aldric subtitles", flush=True)

    csv_aldric_keys = {(r["asset_id"], r["seg_num"]) for r in rows if r["speaker"] == "Aldric"}
    if seen_master_keys != csv_aldric_keys:
        missing = sorted(csv_aldric_keys - seen_master_keys)
        extra = sorted(seen_master_keys - csv_aldric_keys)
        raise RuntimeError(f"Aldric key mismatch after script sync: missing={missing[:5]}, extra={extra[:5]}")

    print(f"Sync complete: {total_messages} messages, {synced_master_segments} Aldric segments updated.", flush=True)
    return 0


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description="Validate Segments_1505 CSV and run Chatterbox-Turbo synthesis.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="Path to exported Segments_1505 CSV")
    parser.add_argument(
        "--mode",
        choices=["validate", "smoke", "full", "check-cutscenes", "sync-scripts"],
        default="validate",
        help="Action to perform",
    )
    parser.add_argument("--voice", default="aldric_rsc_baritone", help="Voice Studio profile ID")
    parser.add_argument("--engine", default="chatterbox-turbo", help="Voice Studio TTS engine")
    parser.add_argument("--fx", default="clean", help="Voice Studio FX preset")
    parser.add_argument("--temperature", type=float, default=0.72)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--repetition-penalty", type=float, default=1.2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--chunk-size", type=int, default=100, help="Lines per batch subprocess in full mode")
    parser.add_argument("--out-dir", type=Path, help="Optional custom output directory override")
    parser.add_argument(
        "--no-skip-existing",
        action="store_true",
        help="Re-synthesize existing WAV files in full mode instead of skipping",
    )
    return parser.parse_args()


def main() -> int:
    """Entry point."""
    args = parse_args()
    if args.chunk_size < 1:
        raise ValueError("--chunk-size must be >= 1")

    rows, summary = parse_and_validate_csv(args.csv)
    print("CSV Validation Summary:", json.dumps(summary, indent=2), flush=True)

    if args.mode == "validate":
        return 0

    if args.mode == "smoke":
        out_dir = args.out_dir or SMOKE_DIR
        out_dir.mkdir(parents=True, exist_ok=True)
        selected = select_smoke_rows(rows)
        lines = [
            build_line_entry(
                row=row,
                out_filename=f"r{row['sheet_row']:03d}_{slugify_tag(tag)}_{row['asset_id']}__seg{row['seg_num']:02d}.wav",
                voice=args.voice,
                engine=args.engine,
                fx=args.fx,
                temperature=args.temperature,
                top_p=args.top_p,
                repetition_penalty=args.repetition_penalty,
                seed=args.seed,
            )
            for tag, row in selected
        ]
        manifest_path = out_dir / "manifest.json"
        manifest_path.write_text(json.dumps({"lines": lines}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        manifest_out = invoke_voice_studio_batch(
            manifest_path=manifest_path,
            out_dir=out_dir,
            voice=args.voice,
            engine=args.engine,
            fx=args.fx,
            skip_existing=False,
        )
        print(f"Smoke test complete -> {manifest_out}")
        return 0

    if args.mode == "full":
        out_dir = args.out_dir or FULL_DIR
        aldric_rows = [r for r in rows if r["speaker"] == "Aldric"]
        manifest_out_path, qa_report_path = run_chunked_full_synthesis(
            aldric_rows=aldric_rows,
            out_dir=out_dir,
            voice=args.voice,
            engine=args.engine,
            fx=args.fx,
            temperature=args.temperature,
            top_p=args.top_p,
            repetition_penalty=args.repetition_penalty,
            seed=args.seed,
            chunk_size=args.chunk_size,
            skip_existing=not args.no_skip_existing,
        )
        print(f"Full synthesis complete ({len(aldric_rows)} segments) -> {manifest_out_path} (QA: {qa_report_path})")
        return 0

    if args.mode == "check-cutscenes":
        segments_dir = args.out_dir or FULL_DIR
        return check_cutscenes(segments_dir, rows)

    if args.mode == "sync-scripts":
        return sync_scripts_from_csv(rows)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
