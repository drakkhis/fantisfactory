#!/usr/bin/env python3
"""Merge validated Arrogant Archmage Aldric drafts and emit Google Sheets payloads + CSV archive."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CATALOG_PATH = REPO_ROOT / "docs" / "narrative" / "vanilla_ada_catalog.json"
SCRIPTS_DIR = REPO_ROOT / "docs" / "narrative" / "scripts"
IN_DIR = REPO_ROOT / "build" / "arrogant_slices" / "input"
OUT_DIR = REPO_ROOT / "build" / "arrogant_slices" / "output"
BUILD_ROOT = REPO_ROOT / "build" / "arrogant_slices"

MERGED_JSON_PATH = REPO_ROOT / "docs" / "narrative" / "arrogant_archmage_v2.json"
CSV_PATH = REPO_ROOT / "docs" / "narrative" / "arrogant_archmage_comparison.csv"
OPS_MESSAGES_PATH = BUILD_ROOT / "ops_messages.json"
OPS_SEGMENTS_PATH = BUILD_ROOT / "ops_segments.json"
RESIZE_RAW_PATH = BUILD_ROOT / "resize_raw.json"
FORMAT_RAW_PATH = BUILD_ROOT / "format_raw.json"

CATEGORY_ORDER = [
    "IntroSequence",
    "Onboarding",
    "Tier1",
    "Tier2",
    "Tier3",
    "Tier4",
    "Tier5",
    "Tier6",
    "Tier7",
    "Tier8",
    "Tier9",
    "ProjectAssembly",
    "OutroSequence",
    "Alien",
    "MAM",
    "Shop",
    "PElevator",
    "Ficsmas",
    "PlayerActions",
    "Weather",
    "Priority_Interruptions",
]
CAT_RANK = {c: i for i, c in enumerate(CATEGORY_ORDER)}

WAVE_LABELS = {
    "wave0_vertical_slice": "Wave 0",
    "wave1_core_tiers_spire": "Wave 1",
    "wave2_mam_shop": "Wave 2",
    "wave3_actions_pelevator_ficsmas_alien": "Wave 3",
}


def hex_to_rgb(hex_color: str) -> dict[str, float]:
    h = hex_color.lstrip("#")
    return {
        "red": int(h[0:2], 16) / 255.0,
        "green": int(h[2:4], 16) / 255.0,
        "blue": int(h[4:6], 16) / 255.0,
    }


def merge_and_build() -> tuple[int, int]:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    vanilla_by_asset = {
        m["assetName"]: m
        for m in catalog.get("messages", [])
        if not m.get("isLegacy", False) and m.get("speakerClassification") != "alien_only"
    }

    current_by_asset: dict[str, dict[str, Any]] = {}
    for sp in sorted(SCRIPTS_DIR.glob("*.json")):
        sd = json.loads(sp.read_text(encoding="utf-8"))
        for m in sd.get("messages", []):
            current_by_asset[m["assetName"]] = m

    input_meta_by_asset: dict[str, dict[str, Any]] = {}
    for ip in sorted(IN_DIR.glob("*.json")):
        id_data = json.loads(ip.read_text(encoding="utf-8"))
        for m in id_data.get("messages", []):
            input_meta_by_asset[m["assetName"]] = m

    draft_by_asset: dict[str, dict[str, Any]] = {}
    for op in sorted(OUT_DIR.glob("*.json")):
        od = json.loads(op.read_text(encoding="utf-8"))
        for m in od.get("messages", []):
            draft_by_asset[m["assetName"]] = m

    missing = sorted(set(input_meta_by_asset.keys()) - set(draft_by_asset.keys()))
    if missing:
        raise RuntimeError(f"Missing drafted messages ({len(missing)}): {missing[:10]}")

    ordered_assets = sorted(
        input_meta_by_asset.keys(),
        key=lambda a: (
            CAT_RANK.get(input_meta_by_asset[a]["category"], 999),
            input_meta_by_asset[a].get("subCategory", ""),
            a,
        ),
    )

    merged_messages: list[dict[str, Any]] = []
    tab1_rows: list[list[Any]] = [[
        "Wave",
        "Category",
        "Asset ID",
        "Trigger Event",
        "Mode & Segments",
        "Original ADA Lines",
        "Current Master Aldric Lines",
        "New Arrogant Archmage Aldric Lines",
        "Review Status",
    ]]
    tab2_rows: list[list[Any]] = [[
        "Wave",
        "Category",
        "Asset ID",
        "Seg #",
        "Speaker",
        "Trigger Event",
        "Original ADA Line",
        "Current Master Aldric Line",
        "New Arrogant Archmage Line",
        "Review Notes",
    ]]

    for asset in ordered_assets:
        meta = input_meta_by_asset[asset]
        van = vanilla_by_asset[asset]
        cur = current_by_asset[asset]
        dft = draft_by_asset[asset]

        merged_messages.append({
            "assetName": asset,
            "wave": meta["wave"],
            "category": meta["category"],
            "subCategory": meta.get("subCategory", ""),
            "audioMode": meta["audioMode"],
            "triggerEvent": meta["triggerEvent"],
            "subtitles": dft["subtitles"],
        })

        wave_short = WAVE_LABELS.get(meta["wave"], meta["wave"])
        cat_label = f"{meta['category']} / {meta['subCategory']}" if meta.get("subCategory") else meta["category"]
        v_subs = van.get("subtitles", [])
        c_subs = cur.get("subtitles", [])
        d_subs = dft.get("subtitles", [])

        n_master = sum(1 for s in d_subs if s["sender"] == "master")
        n_alien = sum(1 for s in d_subs if s["sender"] == "alien")
        if n_alien > 0:
            mode_str = f"{meta['audioMode']} ({len(d_subs)} segs: {n_master} Aldric, {n_alien} Aliens)"
        else:
            mode_str = f"{meta['audioMode']} ({len(d_subs)} segs)"

        has_alien = n_alien > 0
        ada_lines: list[str] = []
        cur_lines: list[str] = []
        new_lines: list[str] = []

        for idx, (vs, cs, ds) in enumerate(zip(v_subs, c_subs, d_subs)):
            sender = ds["sender"]
            v_txt = (vs.get("subtitle") or "").strip()
            c_txt = (cs.get("text") or "").strip()
            d_txt = (ds.get("text") or "").strip()

            if sender == "alien":
                sp_label = "Aliens (Keep)"
                ada_lines.append(f"[Aliens] {v_txt}")
                cur_lines.append(f"[Aliens] {c_txt}")
                new_lines.append(f"[Aliens] {d_txt}")
            elif sender == "pause":
                sp_label = "Pause"
            else:
                sp_label = "Aldric"
                if has_alien:
                    ada_lines.append(f"[ADA] {v_txt}")
                    cur_lines.append(f"[Aldric] {c_txt}")
                    new_lines.append(f"[Aldric] {d_txt}")
                else:
                    ada_lines.append(v_txt)
                    cur_lines.append(c_txt)
                    new_lines.append(d_txt)

            tab2_rows.append([
                wave_short,
                cat_label,
                asset,
                idx,
                sp_label,
                meta["triggerEvent"],
                (vs.get("subtitle") or "").strip(),
                (cs.get("text") or "").strip(),
                (ds.get("text") or "").strip(),
                "",
            ])

        tab1_rows.append([
            wave_short,
            cat_label,
            asset,
            meta["triggerEvent"],
            mode_str,
            "\n".join(ada_lines),
            "\n".join(cur_lines),
            "\n".join(new_lines),
            "Draft",
        ])

    MERGED_JSON_PATH.write_text(
        json.dumps({"count": len(merged_messages), "messages": merged_messages}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    with CSV_PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerows(tab1_rows)

    def make_chunked_ops(tab_name: str, rows: list[list[Any]], chunk_size: int) -> list[dict[str, Any]]:
        ops: list[dict[str, Any]] = []
        end_col = chr(ord("A") + len(rows[0]) - 1)
        for start in range(0, len(rows), chunk_size):
            chunk = rows[start : start + chunk_size]
            r1 = start + 1
            r2 = start + len(chunk)
            ops.append({
                "op": "write",
                "range": f"{tab_name}!A{r1}:{end_col}{r2}",
                "data": chunk,
                "value_input": "RAW",
            })
        return ops

    ops_msg = make_chunked_ops("Messages_628", tab1_rows, 200)
    ops_seg = make_chunked_ops("Segments_1505", tab2_rows, 250)
    OPS_MESSAGES_PATH.write_text(json.dumps(ops_msg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    OPS_SEGMENTS_PATH.write_text(json.dumps(ops_seg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    msg_count = len(tab1_rows) - 1
    seg_count = len(tab2_rows) - 1
    print(f"Merged {msg_count} messages and {seg_count} segments.")
    print(f"  Merged JSON : {MERGED_JSON_PATH}")
    print(f"  CSV archive : {CSV_PATH}")
    print(f"  Batch Tab 1 : {OPS_MESSAGES_PATH} ({len(ops_msg)} chunks)")
    print(f"  Batch Tab 2 : {OPS_SEGMENTS_PATH} ({len(ops_seg)} chunks)")
    return msg_count, seg_count


def emit_format_payloads(sheet1_id: int, sheet2_id: int, n_msgs: int = 628, n_segs: int = 1505) -> None:
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    header_bg = hex_to_rgb("#2E1A47")
    header_fg = hex_to_rgb("#F7E8C8")
    ada_tint = hex_to_rgb("#F5F5F5")
    new_tint = hex_to_rgb("#F7F2FF")

    resize_reqs = [
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet1_id,
                    "gridProperties": {
                        "rowCount": max(650, n_msgs + 20),
                        "columnCount": 9,
                        "frozenRowCount": 1,
                        "frozenColumnCount": 3,
                    },
                },
                "fields": "gridProperties(rowCount,columnCount,frozenRowCount,frozenColumnCount)",
            }
        },
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet2_id,
                    "gridProperties": {
                        "rowCount": max(1550, n_segs + 40),
                        "columnCount": 10,
                        "frozenRowCount": 1,
                        "frozenColumnCount": 4,
                    },
                },
                "fields": "gridProperties(rowCount,columnCount,frozenRowCount,frozenColumnCount)",
            }
        },
    ]
    RESIZE_RAW_PATH.write_text(json.dumps({"requests": resize_reqs}, indent=2) + "\n", encoding="utf-8")

    def col_width_reqs(sid: int, widths: list[int]) -> list[dict[str, Any]]:
        reqs = []
        for idx, px in enumerate(widths):
            reqs.append({
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sid,
                        "dimension": "COLUMNS",
                        "startIndex": idx,
                        "endIndex": idx + 1,
                    },
                    "properties": {"pixelSize": px},
                    "fields": "pixelSize",
                }
            })
        return reqs

    def header_style_req(sid: int, end_col: int) -> dict[str, Any]:
        return {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": end_col},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": header_bg,
                        "textFormat": {"foregroundColor": header_fg, "bold": True, "fontSize": 10},
                        "horizontalAlignment": "CENTER",
                        "verticalAlignment": "MIDDLE",
                        "wrapStrategy": "WRAP",
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,verticalAlignment,wrapStrategy)",
            }
        }

    def body_wrap_req(sid: int, end_row: int, end_col: int) -> dict[str, Any]:
        return {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": end_row, "startColumnIndex": 0, "endColumnIndex": end_col},
                "cell": {
                    "userEnteredFormat": {
                        "verticalAlignment": "TOP",
                        "wrapStrategy": "WRAP",
                    }
                },
                "fields": "userEnteredFormat(verticalAlignment,wrapStrategy)",
            }
        }

    def col_tint_req(sid: int, end_row: int, col_idx: int, rgb: dict[str, float]) -> dict[str, Any]:
        return {
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": end_row, "startColumnIndex": col_idx, "endColumnIndex": col_idx + 1},
                "cell": {"userEnteredFormat": {"backgroundColor": rgb}},
                "fields": "userEnteredFormat.backgroundColor",
            }
        }

    format_reqs: list[dict[str, Any]] = [
        header_style_req(sheet1_id, 9),
        body_wrap_req(sheet1_id, n_msgs + 1, 9),
        col_tint_req(sheet1_id, n_msgs + 1, 5, ada_tint),  # Col F: Original ADA
        col_tint_req(sheet1_id, n_msgs + 1, 7, new_tint),  # Col H: New Arrogant Archmage
        *col_width_reqs(sheet1_id, [95, 165, 250, 320, 175, 420, 420, 460, 130]),
        {
            "setBasicFilter": {
                "filter": {"range": {"sheetId": sheet1_id, "startRowIndex": 0, "endRowIndex": n_msgs + 1, "startColumnIndex": 0, "endColumnIndex": 9}}
            }
        },
        {
            "setDataValidation": {
                "range": {"sheetId": sheet1_id, "startRowIndex": 1, "endRowIndex": n_msgs + 1, "startColumnIndex": 8, "endColumnIndex": 9},
                "rule": {
                    "condition": {
                        "type": "ONE_OF_LIST",
                        "values": [
                            {"userEnteredValue": "Draft"},
                            {"userEnteredValue": "Approved"},
                            {"userEnteredValue": "Needs Edit"},
                            {"userEnteredValue": "Keep Current"},
                        ],
                    },
                    "showCustomUi": True,
                    "strict": True,
                },
            }
        },
        header_style_req(sheet2_id, 10),
        body_wrap_req(sheet2_id, n_segs + 1, 10),
        col_tint_req(sheet2_id, n_segs + 1, 6, ada_tint),  # Col G: Original ADA Line
        col_tint_req(sheet2_id, n_segs + 1, 8, new_tint),  # Col I: New Arrogant Archmage Line
        *col_width_reqs(sheet2_id, [95, 160, 240, 65, 115, 300, 390, 390, 430, 200]),
        {
            "setBasicFilter": {
                "filter": {"range": {"sheetId": sheet2_id, "startRowIndex": 0, "endRowIndex": n_segs + 1, "startColumnIndex": 0, "endColumnIndex": 10}}
            }
        },
    ]

    FORMAT_RAW_PATH.write_text(json.dumps({"requests": format_reqs}, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote resize payload: {RESIZE_RAW_PATH}")
    print(f"Wrote format payload: {FORMAT_RAW_PATH}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Merge Arrogant Archmage Aldric drafts and build Google Sheets payloads.")
    parser.add_argument("--emit-format", nargs=2, type=int, metavar=("SHEET1_ID", "SHEET2_ID"), help="Only emit resize_raw.json and format_raw.json for given sheet IDs.")
    args = parser.parse_args()

    if args.emit_format:
        emit_format_payloads(args.emit_format[0], args.emit_format[1])
        return 0

    merge_and_build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
