#!/usr/bin/env python3
"""Validate rewritten narrative script JSONs against vanilla_ada_catalog.json."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CATALOG_PATH = REPO_ROOT / "docs" / "narrative" / "vanilla_ada_catalog.json"
DEFAULT_SCRIPTS_DIR = REPO_ROOT / "docs" / "narrative" / "scripts"

BANNED_TERMS = [
    r"\bFICSIT\b",
    r"\bFICSMAS\b",
    r"\bADA\b",
    r"\bPioneer\b",
    r"\bPioneers\b",
    r"\bSpace Elevator\b",
    r"\bProject Assembly\b",
    r"\bDrop Pod\b",
    r"\bDrop-Pod\b",
    r"\bBuild Gun\b",
    r"\bXeno-Zapper\b",
    r"\bXeno Zapper\b",
    r"\bChainsaw\b",
    r"\bBiomass Burner\b",
    r"\bMASSAGE-2\b",
    r"\bMAM\b",
    r"\bAWESOME\b",
]
BANNED_REGEX = re.compile("|".join(BANNED_TERMS), re.IGNORECASE)
TAG_REGEX = re.compile(r"\[[^\]]+\]")


def validate_scripts(script_paths: list[Path], catalog_path: Path = CATALOG_PATH) -> list[str]:
    errors: list[str] = []
    if not catalog_path.exists():
        return [f"Missing catalog: {catalog_path}"]

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    active_by_name = {
        m["assetName"]: m
        for m in catalog.get("messages", [])
        if not m.get("isLegacy", False)
    }

    if not script_paths:
        return ["No narrative script JSON files found."]

    seen_assets: dict[str, Path] = {}
    for spath in script_paths:
        try:
            data = json.loads(spath.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{spath}: invalid JSON ({exc})")
            continue

        messages = data.get("messages", [])
        if not isinstance(messages, list) or not messages:
            errors.append(f"{spath}: missing/empty 'messages' list")
            continue

        for msg in messages:
            asset = msg.get("assetName", "")
            ue_path = msg.get("ueObjectPath", "")
            if asset in seen_assets:
                errors.append(f"{spath}: duplicate assetName '{asset}' (already in {seen_assets[asset]})")
                continue
            seen_assets[asset] = spath

            if asset not in active_by_name:
                errors.append(f"{spath}: '{asset}' not found in active vanilla catalog")
                continue

            vanilla = active_by_name[asset]
            if ue_path != vanilla["ueObjectPath"]:
                errors.append(f"{spath} [{asset}]: ueObjectPath mismatch '{ue_path}' != '{vanilla['ueObjectPath']}'")

            audio_mode = msg.get("audioMode")
            if audio_mode not in ("custom_full", "subtitle_only", "fixed_timeline", "mixed_alien_preserve"):
                errors.append(f"{spath} [{asset}]: invalid audioMode '{audio_mode}'")

            for field_name in ("title", "message"):
                val = msg.get(field_name, "")
                if not isinstance(val, str):
                    errors.append(f"{spath} [{asset}]: '{field_name}' must be string")
                    continue
                if m := BANNED_REGEX.search(val):
                    errors.append(f"{spath} [{asset}] {field_name}: banned sci-fi term '{m.group(0)}'")
                if m := TAG_REGEX.search(val):
                    errors.append(f"{spath} [{asset}] {field_name}: bracketed tag '{m.group(0)}' disallowed for qwen-clone")

            subs = msg.get("subtitles", [])
            v_subs = vanilla.get("subtitles", [])
            custom_timeline = bool(msg.get("customTimeline", False)) and audio_mode == "custom_full"
            if not custom_timeline and len(subs) != len(v_subs):
                errors.append(f"{spath} [{asset}]: subtitle count {len(subs)} != vanilla {len(v_subs)}")
                continue

            has_master = False
            has_alien = False
            for idx, seg in enumerate(subs):
                vseg = v_subs[idx] if idx < len(v_subs) else {}
                if seg.get("index") != idx:
                    errors.append(f"{spath} [{asset}] seg {idx}: index mismatch {seg.get('index')}")
                sender = seg.get("sender")
                text = seg.get("text", "")
                if sender not in ("master", "alien", "pause"):
                    errors.append(f"{spath} [{asset}] seg {idx}: invalid sender '{sender}'")
                    continue

                if sender == "alien":
                    has_alien = True
                    if custom_timeline:
                        if not isinstance(text, str) or not text.strip():
                            errors.append(f"{spath} [{asset}] seg {idx}: custom alien subtitle cannot be empty")
                        if m := BANNED_REGEX.search(text):
                            errors.append(f"{spath} [{asset}] seg {idx}: banned sci-fi term '{m.group(0)}' in '{text}'")
                        if m := TAG_REGEX.search(text):
                            errors.append(f"{spath} [{asset}] seg {idx}: bracketed tag '{m.group(0)}' disallowed for qwen-clone")
                    elif text != vseg.get("subtitle", ""):
                        errors.append(f"{spath} [{asset}] seg {idx}: alien text must match vanilla verbatim")
                elif sender == "pause":
                    if custom_timeline:
                        if not isinstance(text, str) or text.strip() != "":
                            errors.append(f"{spath} [{asset}] seg {idx}: custom pause text '{text}' must be blank/whitespace")
                    else:
                        v_raw = vseg.get("subtitle", "")
                        if v_raw.strip() == "":
                            if text.strip() != "":
                                errors.append(f"{spath} [{asset}] seg {idx}: pause text '{text}' must be blank/whitespace for blank vanilla slot")
                        elif text != v_raw or text != "SIGNALS END OF SUBTITLE. DO NOT REMOVE.":
                            errors.append(f"{spath} [{asset}] seg {idx}: pause text '{text}' does not match vanilla '{v_raw}'")
                else:
                    has_master = True
                    if not isinstance(text, str) or not text.strip():
                        errors.append(f"{spath} [{asset}] seg {idx}: master subtitle cannot be empty")
                    if m := BANNED_REGEX.search(text):
                        errors.append(f"{spath} [{asset}] seg {idx}: banned sci-fi term '{m.group(0)}' in '{text}'")
                    if m := TAG_REGEX.search(text):
                        errors.append(f"{spath} [{asset}] seg {idx}: bracketed tag '{m.group(0)}' disallowed for qwen-clone")

                if audio_mode in ("subtitle_only", "fixed_timeline") and seg.get("fixedTimeStamp") is None:
                    errors.append(f"{spath} [{asset}] seg {idx}: {audio_mode} requires numeric fixedTimeStamp")
                if audio_mode == "mixed_alien_preserve":
                    v_ts = seg.get("vanillaTimeStamp")
                    if v_ts is None or not isinstance(v_ts, (int, float)):
                        errors.append(f"{spath} [{asset}] seg {idx}: mixed_alien_preserve requires numeric vanillaTimeStamp")
                    else:
                        cat_ts = float(vseg.get("timeStamp", 0.0))
                        if abs(float(v_ts) - cat_ts) > 0.05:
                            errors.append(
                                f"{spath} [{asset}] seg {idx}: vanillaTimeStamp {v_ts} mismatches catalog {cat_ts}"
                            )

            if audio_mode == "mixed_alien_preserve" and (not has_master or not has_alien):
                errors.append(
                    f"{spath} [{asset}]: mixed_alien_preserve requires >=1 master and >=1 alien segment"
                )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate FantisFactory narrative script JSON files.")
    parser.add_argument("scripts", nargs="*", type=Path, help="Script JSON files (defaults to docs/narrative/scripts/*.json)")
    args = parser.parse_args()

    script_paths = args.scripts or sorted(DEFAULT_SCRIPTS_DIR.glob("*.json"))
    errors = validate_scripts(script_paths)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    total_msgs = sum(len(json.loads(p.read_text(encoding="utf-8")).get("messages", [])) for p in script_paths)
    print(f"Validated {len(script_paths)} script file(s), {total_msgs} message(s) — 0 errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
