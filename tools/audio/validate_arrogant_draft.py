#!/usr/bin/env python3
"""Strict validator for Arrogant Archmage Aldric drafts (anti-paraphrase, lore-clean, no saving-humanity tropes)."""

from __future__ import annotations

import argparse
import glob
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CATALOG_PATH = REPO_ROOT / "docs" / "narrative" / "vanilla_ada_catalog.json"
SCRIPTS_DIR = REPO_ROOT / "docs" / "narrative" / "scripts"

BANNED_SCIFI_REGEX = re.compile(
    "|".join([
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
        r"\bXeno-Basher\b",
        r"\bXeno Basher\b",
        r"\bChainsaw\b",
        r"\bBiomass Burner\b",
        r"\bMASSAGE-2\b",
        r"\bMAM\b",
        r"\bAWESOME\b",
    ]),
    re.IGNORECASE,
)

TAG_REGEX = re.compile(r"\[[^\]]+\]")

CLICHE_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b(save|saving|saved)\s+(humanity|mankind|humankind|the\s+world|the\s+realm|mortals|earth|everyone|civilization)\b", re.IGNORECASE),
    re.compile(r"\b(humanity|mankind|humankind|kittens?\s+and\s+pupp(y|ies)|pupp(y|ies)\s+and\s+kittens?|stray\s+hounds?)\b", re.IGNORECASE),
    re.compile(
        r"\b(Treatise\s+mastered|Milestone\s+reached|Convoy\s+severance|Forgiveness\s+Program|Mercy\s+Ledger|"
        r"local\s+instance|local\s+projection|sending-echo|stand\s+(head\s+and\s+shoulders\s+)?above\s+floors|"
        r"efficiency\s+metrics|outside\s+typical\s+parameters|sustenance\s+budget|corporate\s+policy|"
        r"deducted\s+from\s+your)\b",
        re.IGNORECASE,
    ),
]

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by", "can", "could",
    "did", "do", "does", "doing", "done", "for", "from", "had", "has", "have", "having", "he",
    "her", "here", "hers", "him", "his", "how", "i", "if", "in", "into", "is", "it", "its",
    "itself", "just", "ll", "m", "may", "me", "might", "more", "most", "much", "must", "my",
    "myself", "no", "nor", "not", "now", "of", "off", "on", "once", "only", "or", "other",
    "our", "ours", "out", "over", "own", "re", "s", "same", "shall", "she", "should", "so",
    "some", "such", "t", "than", "that", "the", "their", "theirs", "them", "then", "there",
    "these", "they", "this", "those", "though", "through", "to", "too", "under", "until", "up",
    "ve", "very", "was", "we", "were", "what", "when", "where", "which", "while", "who",
    "whom", "why", "will", "with", "would", "you", "your", "yours", "yourself",
    # Canonical FantisFactory nouns stripped before Jaccard check
    "aldric", "apprentice", "spire", "keep", "elders", "elderglen", "timber", "stone",
    "iron", "copper", "coal", "steam", "water", "aether", "frosttide", "guild", "vault",
    "altar", "study", "tower", "magic", "arcane", "master", "ascension", "rel", "relic",
    "rellics", "relics", "craft", "workshop", "workshops", "conduit", "conduits",
}


def content_words(text: str) -> set[str]:
    tokens = re.findall(r"[a-z]+", text.lower())
    return {t for t in tokens if len(t) > 2 and t not in STOPWORDS}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def load_reference_texts() -> tuple[dict[str, str], dict[str, str]]:
    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    ada_by_asset: dict[str, str] = {}
    for m in cat.get("messages", []):
        if m.get("isLegacy"):
            continue
        lines = [
            s.get("subtitle", "").strip()
            for s in m.get("subtitles", [])
            if "alien" not in (s.get("senderClass") or "").lower()
            and s.get("subtitle", "").strip()
            and s.get("subtitle", "").strip() != "SIGNALS END OF SUBTITLE. DO NOT REMOVE."
        ]
        ada_by_asset[m["assetName"]] = " ".join(lines)

    curr_by_asset: dict[str, str] = {}
    for p in sorted(SCRIPTS_DIR.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        for m in d.get("messages", []):
            lines = [
                s.get("text", "").strip()
                for s in m.get("subtitles", [])
                if s.get("sender") == "master" and s.get("text", "").strip()
            ]
            curr_by_asset[m["assetName"]] = " ".join(lines)

    return ada_by_asset, curr_by_asset


def validate_messages(
    draft_msgs: list[dict[str, Any]],
    ref_msgs_by_asset: dict[str, dict[str, Any]],
    ada_texts: dict[str, str],
    curr_texts: dict[str, str],
) -> list[str]:
    errors: list[str] = []
    seen_assets: set[str] = set()
    seen_master_bodies: dict[str, str] = {}

    for m in draft_msgs:
        asset = m.get("assetName", "")
        if not asset:
            errors.append("Draft message missing 'assetName'")
            continue
        if asset in seen_assets:
            errors.append(f"[{asset}]: duplicate assetName in draft")
            continue
        seen_assets.add(asset)

        if asset not in ref_msgs_by_asset:
            errors.append(f"[{asset}]: unexpected assetName not in reference set")
            continue

        ref = ref_msgs_by_asset[asset]
        ref_subs = ref.get("subtitles", [])
        draft_subs = m.get("subtitles", [])
        if not isinstance(draft_subs, list) or len(draft_subs) != len(ref_subs):
            errors.append(f"[{asset}]: subtitle count {len(draft_subs) if isinstance(draft_subs, list) else 'invalid'} != expected {len(ref_subs)}")
            continue

        master_lines: list[str] = []
        for idx, (rseg, dseg) in enumerate(zip(ref_subs, draft_subs)):
            if dseg.get("index") != idx:
                errors.append(f"[{asset}] seg {idx}: index mismatch {dseg.get('index')}")
            sender = dseg.get("sender")
            exp_sender = rseg.get("sender")
            if sender != exp_sender:
                errors.append(f"[{asset}] seg {idx}: sender '{sender}' != expected '{exp_sender}'")
                continue

            text = dseg.get("text", "")
            if not isinstance(text, str):
                errors.append(f"[{asset}] seg {idx}: text must be string")
                continue

            if sender in ("alien", "pause"):
                exp_text = rseg.get("verbatimText", "")
                if exp_sender == "pause" and exp_text.strip() == "":
                    if text.strip() != "":
                        errors.append(f"[{asset}] seg {idx}: blank pause slot must remain blank")
                elif text != exp_text:
                    errors.append(f"[{asset}] seg {idx}: {sender} text must match verbatim ({text!r} != {exp_text!r})")
                continue

            # master segment checks
            clean_text = text.strip()
            if not clean_text:
                errors.append(f"[{asset}] seg {idx}: master line cannot be empty")
                continue

            if match := BANNED_SCIFI_REGEX.search(clean_text):
                errors.append(f"[{asset}] seg {idx}: banned sci-fi term '{match.group(0)}' in '{clean_text}'")

            if match := TAG_REGEX.search(clean_text):
                errors.append(f"[{asset}] seg {idx}: bracketed direction tag '{match.group(0)}' disallowed")

            for pat in CLICHE_PATTERNS:
                if match := pat.search(clean_text):
                    errors.append(f"[{asset}] seg {idx}: forbidden ADA/humanity cliche '{match.group(0)}' in '{clean_text}'")

            words = clean_text.split()
            if len(words) > 32:
                errors.append(f"[{asset}] seg {idx}: {len(words)} words > 32 limit ('{clean_text}')")

            if ref.get("audioMode") == "fixed_timeline" and "slotBudgetSec" in rseg:
                budget = float(rseg["slotBudgetSec"])
                max_w = max(5, int(budget * 2.8))
                if len(words) > max_w:
                    errors.append(
                        f"[{asset}] seg {idx}: fixed_timeline {len(words)} words exceeds budget {max_w} for {budget:.2f}s ('{clean_text}')"
                    )

            master_lines.append(clean_text)

        full_body = " ".join(master_lines)
        norm_body = " ".join(full_body.lower().split())
        if norm_body in seen_master_bodies:
            errors.append(f"[{asset}]: duplicate Master Aldric text with {seen_master_bodies[norm_body]}")
        else:
            seen_master_bodies[norm_body] = asset

        # Anti-paraphrase overlap check
        cw_new = content_words(full_body)
        if len(cw_new) >= 6:
            cw_ada = content_words(ada_texts.get(asset, ""))
            cw_cur = content_words(curr_texts.get(asset, ""))
            j_ada = jaccard(cw_new, cw_ada)
            j_cur = jaccard(cw_new, cw_cur)
            if j_ada > 0.35:
                overlap = sorted(cw_new & cw_ada)
                errors.append(f"[{asset}]: too close to original ADA (Jaccard={j_ada:.2f} > 0.35, shared={overlap})")
            if j_cur > 0.35:
                overlap = sorted(cw_new & cw_cur)
                errors.append(f"[{asset}]: too close to current Aldric (Jaccard={j_cur:.2f} > 0.35, shared={overlap})")

    missing = sorted(set(ref_msgs_by_asset.keys()) - seen_assets)
    if missing:
        errors.append(f"Missing {len(missing)} asset(s): {missing[:10]}")

    return errors


def load_all_input_refs() -> dict[str, dict[str, Any]]:
    in_dir = REPO_ROOT / "build" / "arrogant_slices" / "input"
    refs: dict[str, dict[str, Any]] = {}
    for p in sorted(in_dir.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        for m in d.get("messages", []):
            refs[m["assetName"]] = m
    return refs


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Arrogant Archmage Aldric slice or merged JSON.")
    parser.add_argument("--slice", nargs=2, metavar=("INPUT_JSON", "OUTPUT_JSON"), help="Validate one slice output against its input skeleton.")
    parser.add_argument("--all", type=Path, help="Validate complete merged 628-message JSON.")
    args = parser.parse_args()

    if bool(args.slice) == bool(args.all):
        parser.error("Specify exactly one of --slice or --all")

    ada_texts, curr_texts = load_reference_texts()

    if args.slice:
        in_path, out_path = Path(args.slice[0]), Path(args.slice[1])
        in_data = json.loads(in_path.read_text(encoding="utf-8"))
        out_data = json.loads(out_path.read_text(encoding="utf-8"))
        ref_map = {m["assetName"]: m for m in in_data.get("messages", [])}
        draft_msgs = out_data.get("messages", [])
        errors = validate_messages(draft_msgs, ref_map, ada_texts, curr_texts)
        label = out_path.name
    else:
        ref_map = load_all_input_refs()
        out_data = json.loads(args.all.read_text(encoding="utf-8"))
        draft_msgs = out_data.get("messages", [])
        errors = validate_messages(draft_msgs, ref_map, ada_texts, curr_texts)
        label = args.all.name

    if errors:
        for e in errors[:40]:
            print(f"ERROR: {e}", file=sys.stderr)
        if len(errors) > 40:
            print(f"... plus {len(errors) - 40} more errors", file=sys.stderr)
        return 1

    seg_total = sum(len(m.get("subtitles", [])) for m in draft_msgs)
    print(f"OK [{label}]: {len(draft_msgs)} messages, {seg_total} segments — 0 errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
