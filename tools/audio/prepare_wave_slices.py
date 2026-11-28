#!/usr/bin/env python3
"""Split remaining vanilla ADA messages into 13 thematic authoring slices and merge validated outputs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CATALOG_PATH = REPO_ROOT / "docs" / "narrative" / "vanilla_ada_catalog.json"
WAVE0_PATH = REPO_ROOT / "docs" / "narrative" / "scripts" / "wave0_vertical_slice.json"
SCRIPTS_DIR = REPO_ROOT / "docs" / "narrative" / "scripts"
SLICE_IN_DIR = REPO_ROOT / "build" / "narrative_slices" / "input"
SLICE_OUT_DIR = REPO_ROOT / "build" / "narrative_slices" / "output"

WAVE_SLICES: dict[str, list[str]] = {
    "wave1_core_tiers_spire": ["slice_1a", "slice_1b", "slice_1c"],
    "wave2_mam_shop": ["slice_2a", "slice_2b", "slice_2c", "slice_2d"],
    "wave3_actions_pelevator_ficsmas_alien": [
        "slice_3a",
        "slice_3b",
        "slice_3c",
        "slice_3d",
        "slice_3e",
        "slice_3f",
    ],
}


def classify_sender(sub: dict[str, Any]) -> str:
    sc = (sub.get("senderClass") or "").lower()
    text = sub.get("subtitle") or ""
    if "alien" in sc:
        return "alien"
    if not text.strip() or text == "SIGNALS END OF SUBTITLE. DO NOT REMOVE.":
        return "pause"
    return "master"


def build_input_record(msg: dict[str, Any]) -> dict[str, Any]:
    asset = msg["assetName"]
    if asset == "MSG_OutroSequence":
        audio_mode = "fixed_timeline"
    elif msg["speakerClassification"] == "mixed_ada_alien":
        audio_mode = "mixed_alien_preserve"
    else:
        audio_mode = "custom_full"

    subs_out = []
    for idx, s in enumerate(msg.get("subtitles", [])):
        sender = classify_sender(s)
        ts = float(s.get("timeStamp", 0.0))
        entry: dict[str, Any] = {
            "index": idx,
            "sender": sender,
            "vanillaTimeStamp": round(ts, 4),
            "vanillaText": s.get("subtitle") or "",
        }
        if audio_mode == "fixed_timeline":
            entry["fixedTimeStamp"] = round(ts, 4)
        if s.get("presentationSlide"):
            entry["presentationSlide"] = s["presentationSlide"]
        subs_out.append(entry)

    return {
        "assetName": asset,
        "ueObjectPath": msg["ueObjectPath"],
        "category": msg["category"],
        "subCategory": msg.get("subCategory", ""),
        "audioMode": audio_mode,
        "triggerDelay": msg.get("triggerDelay", 0),
        "vanillaTitle": msg.get("title") or "",
        "vanillaMessage": msg.get("message") or "",
        "subtitles": subs_out,
    }


def split_slices() -> dict[str, int]:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    wave0 = json.loads(WAVE0_PATH.read_text(encoding="utf-8"))
    done_names = {m["assetName"] for m in wave0.get("messages", [])}

    remaining = [
        m
        for m in catalog.get("messages", [])
        if not m.get("isLegacy", False)
        and m.get("speakerClassification") != "alien_only"
        and m["assetName"] not in done_names
    ]

    by_slice: dict[str, list[dict[str, Any]]] = {
        sid: []
        for sids in WAVE_SLICES.values()
        for sid in sids
    }

    mam_ada: list[dict[str, Any]] = []
    mam_mixed: list[dict[str, Any]] = []
    player_actions: list[dict[str, Any]] = []
    pelevator_msgs: list[dict[str, Any]] = []
    alien_msgs: list[dict[str, Any]] = []

    for m in sorted(remaining, key=lambda x: (x["category"], x["assetName"])):
        cat = m["category"]
        if cat in ("Tier2", "Tier3", "Tier4", "Tier5"):
            by_slice["slice_1a"].append(m)
        elif cat in ("Tier6", "Tier7", "Tier8", "Tier9"):
            by_slice["slice_1b"].append(m)
        elif cat in ("ProjectAssembly", "Priority_Interruptions", "Weather", "OutroSequence"):
            by_slice["slice_1c"].append(m)
        elif cat == "MAM":
            if m["speakerClassification"] == "mixed_ada_alien":
                mam_mixed.append(m)
            else:
                mam_ada.append(m)
        elif cat == "Shop":
            by_slice["slice_2d"].append(m)
        elif cat == "PlayerActions":
            player_actions.append(m)
        elif cat == "PElevator":
            pelevator_msgs.append(m)
        elif cat == "Alien":
            alien_msgs.append(m)
        elif cat == "Ficsmas":
            by_slice["slice_3f"].append(m)
        else:
            raise RuntimeError(f"Unhandled category '{cat}' for {m['assetName']}")

    by_slice["slice_2a"] = mam_ada[:55]
    by_slice["slice_2b"] = mam_ada[55:110]
    by_slice["slice_2c"] = mam_ada[110:] + mam_mixed

    by_slice["slice_3a"] = player_actions[:56]
    by_slice["slice_3b"] = player_actions[56:112]
    by_slice["slice_3c"] = player_actions[112:168]
    by_slice["slice_3d"] = player_actions[168:]
    by_slice["slice_3e"] = pelevator_msgs + alien_msgs

    SLICE_IN_DIR.mkdir(parents=True, exist_ok=True)
    SLICE_OUT_DIR.mkdir(parents=True, exist_ok=True)

    counts: dict[str, int] = {}
    seen_total = 0
    for wave_name, slice_ids in WAVE_SLICES.items():
        for sid in slice_ids:
            msgs = by_slice[sid]
            records = [build_input_record(m) for m in msgs]
            out_path = SLICE_IN_DIR / f"{sid}.json"
            out_path.write_text(
                json.dumps(
                    {
                        "sliceId": sid,
                        "wave": wave_name,
                        "interSegmentPauseSec": 0.25,
                        "messageCount": len(records),
                        "messages": records,
                    },
                    indent=2,
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )
            counts[sid] = len(records)
            seen_total += len(records)

    if seen_total != len(remaining):
        raise RuntimeError(f"Slice count mismatch: {seen_total} != {len(remaining)}")
    return counts


def merge_waves() -> dict[str, int]:
    merged_counts: dict[str, int] = {}
    for wave_name, slice_ids in WAVE_SLICES.items():
        all_msgs: list[dict[str, Any]] = []
        for sid in slice_ids:
            out_file = SLICE_OUT_DIR / f"{sid}.json"
            if not out_file.exists():
                raise RuntimeError(f"Missing authored slice output: {out_file}")
            data = json.loads(out_file.read_text(encoding="utf-8"))
            all_msgs.extend(data.get("messages", []))

        wave_path = SCRIPTS_DIR / f"{wave_name}.json"
        wave_path.write_text(
            json.dumps(
                {
                    "wave": wave_name,
                    "interSegmentPauseSec": 0.25,
                    "messages": all_msgs,
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        merged_counts[wave_name] = len(all_msgs)
    return merged_counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Split or merge FantisFactory narrative authoring slices.")
    parser.add_argument("--merge", action="store_true", help="Merge 13 authored output slices into wave1..3 script JSONs")
    args = parser.parse_args()

    if args.merge:
        counts = merge_waves()
        for w, c in counts.items():
            print(f"Merged {w}.json: {c} messages")
        print(f"Total merged across waves 1-3: {sum(counts.values())}")
    else:
        counts = split_slices()
        for sid, c in counts.items():
            print(f"{sid}: {c} messages")
        print(f"Total prepared across 13 slices: {sum(counts.values())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
