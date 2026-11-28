#!/usr/bin/env python3
"""Generate human-readable VANILLA_ADA_INVENTORY.md from vanilla_ada_catalog.json."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CATALOG_PATH = REPO_ROOT / "docs" / "narrative" / "vanilla_ada_catalog.json"
INVENTORY_PATH = REPO_ROOT / "docs" / "narrative" / "VANILLA_ADA_INVENTORY.md"


def is_ada_sender(sender_class: str, legacy_sender: str = "", pkg_path: str = "") -> bool:
    sc = sender_class or legacy_sender
    if not sc:
        return "/Alien/" not in pkg_path
    return "Sender_ADA" in sc


def is_alien_sender(sender_class: str, legacy_sender: str = "", pkg_path: str = "") -> bool:
    sc = sender_class or legacy_sender
    if not sc:
        return "/Alien/" in pkg_path
    return "Sender_Aliens" in sc


def short_sender(sender_class: str) -> str:
    if not sender_class:
        return "(default)"
    return sender_class.rsplit(".", 1)[-1]


def fmt_duration(audio_info: dict | None) -> str:
    if not audio_info or not audio_info.get("loaded"):
        return "N/A"
    dur = audio_info.get("maximumDuration")
    return f"{dur:.2f}s" if isinstance(dur, (int, float)) else "N/A"


def md_escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\r\n", " ").replace("\n", " ")


def build_inventory(catalog: dict) -> str:
    summary = catalog["summary"]
    senders = catalog["senders"]
    messages = catalog["messages"]
    extra_assets = catalog.get("extraSubtitleAssets", [])

    active = [m for m in messages if not m.get("isLegacy", False)]
    legacy = [m for m in messages if m.get("isLegacy", False)]

    lines: list[str] = [
        "# Vanilla ADA & Narrative Inventory (Extracted from Game Data)",
        "",
        f"- **Generated (UTC):** `{catalog['generatedAtUtc']}`",
        f"- **English Localization Entries Loaded:** `{catalog['localizationEntriesLoaded']}`",
        f"- **Total `UFGMessage` Assets:** `{summary['totalMessages']}` (`{summary['activeMessages']}` active, `{summary['legacyMessages']}` legacy skipped)",
        f"- **Unique `UAkAudioEvent`s Loaded:** `{summary['uniqueAudioEventsLoaded']}` (`{summary['errorsCount']}` extraction errors)",
        f"- **Active Speaker Breakdown:** `ada_only={summary['activeBySpeakerClassification'].get('ada_only', 0)}`, "
        f"`mixed_ada_alien={summary['activeBySpeakerClassification'].get('mixed_ada_alien', 0)}`, "
        f"`alien_only={summary['activeBySpeakerClassification'].get('alien_only', 0)}`",
        f"- **Active Spoken Counts:** `{summary['totalActiveAdaSegments']}` ADA segments (`{summary['totalActiveAdaWords']}` words), "
        f"`{summary['totalActiveAlienSegments']}` Alien segments",
        "",
        "---",
        "",
        "## 1. Message Sender Assets (`UFGMessageSender`)",
        "",
        "| Asset | Sender Name | Import Tag | Jingle | Presentation Music | Logo Material |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    for s in senders:
        jingle = s.get("messageJingle", "").rsplit(".", 1)[-1] or "—"
        music = s.get("presentationMusic", "").rsplit(".", 1)[-1] or "—"
        logo = s.get("logoMaterial", "").rsplit(".", 1)[-1] or "—"
        lines.append(
            f"| `{s['assetName']}` | `{s.get('senderName', '')}` | `{s.get('importTag', '')}` | `{jingle}` | `{music}` | `{logo}` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 2. Active Categories Summary (Non-Legacy)",
        "",
        "| Category | Msgs | `ada_only` | `mixed_ada_alien` | `alien_only` | ADA Segs | ADA Words | Sum Vanilla Dur |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])

    by_cat: dict[str, list[dict]] = defaultdict(list)
    for m in active:
        by_cat[m["category"]].append(m)

    total_dur = 0.0
    for cat in sorted(by_cat, key=str.casefold):
        items = by_cat[cat]
        ada_only = sum(1 for m in items if m["speakerClassification"] == "ada_only")
        mixed = sum(1 for m in items if m["speakerClassification"] == "mixed_ada_alien")
        alien_only = sum(1 for m in items if m["speakerClassification"] == "alien_only")
        ada_segs = 0
        ada_words = 0
        cat_dur = 0.0
        has_dur = False
        for m in items:
            for seg in m.get("subtitles", []):
                if is_ada_sender(seg.get("senderClass", ""), m.get("legacySenderClass", ""), m["packagePath"]):
                    ada_segs += 1
                    ada_words += len(seg.get("subtitle", "").split())
            ae = m.get("audioEventInfo") or {}
            if ae.get("loaded") and isinstance(ae.get("maximumDuration"), (int, float)):
                cat_dur += float(ae["maximumDuration"])
                has_dur = True
        total_dur += cat_dur
        dur_str = f"{cat_dur:.1f}s ({cat_dur / 60.0:.1f}m)" if has_dur else "—"
        lines.append(
            f"| `{cat}` | {len(items)} | {ada_only} | {mixed} | {alien_only} | {ada_segs} | {ada_words} | {dur_str} |"
        )

    lines.append(
        f"| **TOTAL ACTIVE** | **{len(active)}** | **{sum(1 for m in active if m['speakerClassification'] == 'ada_only')}** | "
        f"**{sum(1 for m in active if m['speakerClassification'] == 'mixed_ada_alien')}** | "
        f"**{sum(1 for m in active if m['speakerClassification'] == 'alien_only')}** | "
        f"**{summary['totalActiveAdaSegments']}** | **{summary['totalActiveAdaWords']}** | "
        f"**{total_dur:.1f}s ({total_dur / 60.0:.1f}m)** |"
    )

    lines.extend([
        "",
        f"> Note: `{len(legacy)}` deprecated assets under `LegacyMessages/` are excluded above (`mIsLegacyMessage=true` or legacy path).",
        "",
        "---",
        "",
        "## 3. Mixed & Alien Conversations Audit (`Alien/`, `MAM/`, `PlayerActions/`)",
        "",
        "### 3A. `Alien/` (27 Messages — Mercer Sphere / Somersloop Exchanges)",
        "",
        "| Asset | Audio Event | Dur | Turns (`A`=ADA, `X`=Alien) | ADA Turns | Alien Turns |",
        "| :--- | :--- | ---: | :--- | ---: | ---: |",
    ])

    for m in sorted(by_cat.get("Alien", []), key=lambda x: x["assetName"]):
        seq = []
        ada_n = 0
        alien_n = 0
        for seg in m.get("subtitles", []):
            sc = seg.get("senderClass", "")
            if is_alien_sender(sc, m.get("legacySenderClass", ""), m["packagePath"]):
                seq.append("X")
                alien_n += 1
            elif is_ada_sender(sc, m.get("legacySenderClass", ""), m["packagePath"]):
                seq.append("A")
                ada_n += 1
            else:
                seq.append("?")
        ev_name = m.get("audioEventPath", "").rsplit(".", 1)[-1] or "—"
        lines.append(
            f"| `{m['assetName']}` | `{ev_name}` | {fmt_duration(m.get('audioEventInfo'))} | `{''.join(seq)}` | {ada_n} | {alien_n} |"
        )

    other_alien = [
        m for m in active
        if m["category"] != "Alien" and m["speakerClassification"] != "ada_only"
    ]
    if other_alien:
        lines.extend([
            "",
            f"### 3B. Other Mixed / Alien-Only Messages Outside `Alien/` ({len(other_alien)} Messages)",
            "",
            "| Category | Asset | Classification | Dur | Turns (`A`=ADA, `X`=Alien) |",
            "| :--- | :--- | :--- | ---: | :--- |",
        ])
        for m in sorted(other_alien, key=lambda x: (x["category"], x["assetName"])):
            seq = []
            for seg in m.get("subtitles", []):
                sc = seg.get("senderClass", "")
                if is_alien_sender(sc, m.get("legacySenderClass", ""), m["packagePath"]):
                    seq.append("X")
                elif is_ada_sender(sc, m.get("legacySenderClass", ""), m["packagePath"]):
                    seq.append("A")
                else:
                    seq.append("?")
            lines.append(
                f"| `{m['category']}` | `{m['assetName']}` | `{m['speakerClassification']}` | "
                f"{fmt_duration(m.get('audioEventInfo'))} | `{''.join(seq)}` |"
            )

    lines.extend([
        "",
        "---",
        "",
        "## 4. Extra Non-`UFGMessage` UI/Cutscene Subtitle Assets",
        "",
    ])
    if not extra_assets:
        lines.append("None found.")
    else:
        for ea in extra_assets:
            lines.append(f"### `{ea['assetName']}` (`{ea['packagePath']}`)")
            lines.append("")
            for t in ea.get("texts", []):
                lines.append(f"- `{t['exportType']}.{t['propertyPath']}`: `{md_escape(t['text'])}`")
            lines.append("")

    vs_msgs = [m for m in active if m["category"] in ("IntroSequence", "Onboarding", "Tier1")]
    lines.extend([
        "---",
        "",
        f"## 5. Vertical Slice Verbatim Dump (`IntroSequence/`, `Onboarding/`, `Tier1/` — {len(vs_msgs)} Messages)",
        "",
    ])

    for m in sorted(vs_msgs, key=lambda x: (x["category"], x["assetName"])):
        ae = m.get("audioEventInfo") or {}
        lines.append(f"### `{m['assetName']}` (`{m['category']}`)")
        lines.append(f"- **UE Object:** `{m['ueObjectPath']}`")
        lines.append(f"- **Title (`mTitle`):** `{md_escape(m.get('title', ''))}`")
        lines.append(f"- **Audio Event:** `{m.get('audioEventPath', '') or 'NONE'}` (Duration: `{fmt_duration(ae)}`)")
        lines.append(f"- **Trigger (`{m.get('triggerClass', '') or 'None'}`):** `{json.dumps(m.get('triggerSummary', {}), ensure_ascii=False)}`")
        if m.get("message"):
            lines.append(f"- **Inbox Body (`mMessage`):** {md_escape(m['message'])}")
        lines.append("")
        lines.append("| # | Time (s) | Sender | Subtitle (`mSubtitles[i]`) |")
        lines.append("| ---: | ---: | :--- | :--- |")
        for seg in m.get("subtitles", []):
            lines.append(
                f"| {seg['index']} | {seg['timeStamp']:.2f} | `{short_sender(seg.get('senderClass', ''))}` | {md_escape(seg.get('subtitle', ''))} |"
            )
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    INVENTORY_PATH.write_text(build_inventory(catalog), encoding="utf-8")
    print(f"Wrote {INVENTORY_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
