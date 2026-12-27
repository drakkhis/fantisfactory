#!/usr/bin/env python3
"""
Inspect Satisfactory's vanilla CommunityResources/Docs/en-US.json catalog.

Examples:
  .venv/bin/python tools/inspect_vanilla.py search chainsaw
  .venv/bin/python tools/inspect_vanilla.py search smelter --class FGBuildableManufacturer
  .venv/bin/python tools/inspect_vanilla.py tier0-audit
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

DEFAULT_DOCS_JSON = Path(
    "/mnt/Games/SteamLibrary/steamapps/common/Satisfactory/CommunityResources/Docs/en-US.json"
)


def load_docs(path: Path) -> list[dict[str, Any]]:
    raw = path.read_bytes()
    encoding = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    return json.loads(raw.decode(encoding))


def iter_entries(groups: list[dict[str, Any]]):
    for grp in groups:
        native = grp.get("NativeClass", "").split(".")[-1].rstrip("'")
        for cls in grp.get("Classes", []):
            yield native, cls


def cmd_search(groups: list[dict[str, Any]], query: str, class_filter: str | None, limit: int) -> int:
    q = query.lower()
    cf = class_filter.lower() if class_filter else None
    count = 0

    for native, cls in iter_entries(groups):
        if cf and cf not in native.lower():
            continue
        cname = cls.get("ClassName", "")
        dname = cls.get("mDisplayName", "")
        desc = cls.get("mDescription", "")
        if q in cname.lower() or q in dname.lower() or q in desc.lower():
            print(f"[{native}] {cname} | {dname}")
            count += 1
            if count >= limit:
                break

    print(f"--- Found {count} matching entry(ies) (limit={limit}) ---")
    return 0


def cmd_tier0_audit(groups: list[dict[str, Any]]) -> int:
    exact_targets = [
        "Desc_Wood_C",
        "Desc_Stone_C",
        "Desc_OreIron_C",
        "Desc_OreCopper_C",
        "Desc_Leaves_C",
        "Desc_Chainsaw_C",
        "Equip_Chainsaw_C",
        "Build_ConveyorBeltMk1_C",
        "Build_SmelterMk1_C",
        "Build_ConstructorMk1_C",
        "Build_GeneratorBiomass_Automated_C",
        "Build_SpaceElevator_C",
        "Build_TradingPost_C",
        "Build_WorkBench_C",
    ]

    found: dict[str, list[tuple[str, dict[str, Any]]]] = {k: [] for k in exact_targets}
    tutorials: list[tuple[str, dict[str, Any]]] = []

    for native, cls in iter_entries(groups):
        cname = cls.get("ClassName", "")
        if cname in found:
            found[cname].append((native, cls))
        if cname.startswith("Schematic_Tutorial"):
            tutorials.append((native, cls))

    print("=== Tier 0-1 Vanilla Satisfactory Class Audit ===")
    for target in exact_targets:
        hits = found[target]
        if not hits:
            print(f"  [MISS] {target}")
            continue
        for native, cls in hits:
            dname = cls.get("mDisplayName") or "(no display name)"
            extra = ""
            if "mEnergyValue" in cls and cls["mEnergyValue"]:
                extra += f" energy={cls['mEnergyValue']}"
            if "mStackSize" in cls and cls["mStackSize"]:
                extra += f" stack={cls['mStackSize']}"
            if "mSpeed" in cls and cls["mSpeed"]:
                extra += f" speed={cls['mSpeed']}"
            print(f"  [OK]   {target:<36} ({native}) -> {dname}{extra}")

    print("\n=== Tutorial / HUB Upgrade Schematics ===")
    for native, cls in sorted(tutorials, key=lambda x: x[1].get("ClassName", "")):
        cname = cls.get("ClassName", "")
        dname = cls.get("mDisplayName", "")
        cost = cls.get("mCost", "")
        print(f"  [OK]   {cname:<36} ({native}) -> {dname} | cost={cost}")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Query Satisfactory vanilla Docs/en-US.json")
    parser.add_argument("--docs", type=Path, default=DEFAULT_DOCS_JSON, help="Path to en-US.json")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search classes by name/display name/description")
    p_search.add_argument("query", help="Case-insensitive search substring")
    p_search.add_argument("--class", dest="native_class", default=None, help="Filter by NativeClass substring")
    p_search.add_argument("--limit", type=int, default=40, help="Max results (default 40)")

    sub.add_parser("tier0-audit", help="Audit core Tier 0-1 vanilla Satisfactory classes")

    args = parser.parse_args()
    if not args.docs.exists():
        print(f"ERROR: Docs JSON not found at {args.docs}", file=sys.stderr)
        return 1

    groups = load_docs(args.docs)
    if args.cmd == "search":
        return cmd_search(groups, args.query, args.native_class, args.limit)
    return cmd_tier0_audit(groups)


if __name__ == "__main__":
    import sys

    raise SystemExit(main())
