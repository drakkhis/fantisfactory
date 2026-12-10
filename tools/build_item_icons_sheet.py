#!/usr/bin/env python3
"""Build a visual Item_Icons comparison spreadsheet (.xlsx with embedded cell PNGs) for FantisFactory."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
PROG_CPP_PATH = REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "FantisProgressionContent.cpp"
EN_US_PATH = Path("/mnt/Games/SteamLibrary/steamapps/common/Satisfactory/CommunityResources/Docs/en-US.json")
EXPORTS_ROOT = REPO_ROOT / "assets" / "exports"

BUILD_ROOT = REPO_ROOT / "build" / "item_icons"
CATALOG_OUT_PATH = BUILD_ROOT / "item_icon_catalog.json"
VANILLA_RAW_DIR = BUILD_ROOT / "vanilla_raw"
THUMBS_OLD_DIR = BUILD_ROOT / "thumbs_old"
THUMBS_NEW_DIR = BUILD_ROOT / "thumbs_new"
XLSX_OUT_PATH = BUILD_ROOT / "item_icons_import.xlsx"
FORMAT_RAW_PATH = BUILD_ROOT / "item_icons_format_raw.json"

sys.path.insert(0, str(REPO_ROOT / "tools"))
import export_name_changes_tab as enc  # noqa: E402

CATEGORY_ORDER = [
    "Resources & Parts",
    "Equipment & Tools",
    "Vehicles & Carts",
    "Customizer Materials",
    "New FantisFactory Items",
]
CAT_RANK = {c: i for i, c in enumerate(CATEGORY_ORDER)}

NEW_CUSTOM_ITEMS = [
    {
        "assetId": "Desc_FF_WoodcuttersAxe_C",
        "category": "New FantisFactory Items",
        "vanillaName": "(New Mod Addition — Tier 0 Forestry Axe)",
        "newName": "Woodcutter's Axe",
        "descriptorPackagePath": "",
        "vanillaIconPath": "",
        "newIconStem": "T_Icon_WoodcuttersAxe_512",
        "status": "New Addition",
    },
    {
        "assetId": "Desc_FF_TimberPlanks_C",
        "category": "New FantisFactory Items",
        "vanillaName": "(New Mod Addition — Tier 0/1 Construction Lumber)",
        "newName": "Timber Planks",
        "descriptorPackagePath": "",
        "vanillaIconPath": "",
        "newIconStem": "T_Icon_TimberPlanks_512",
        "status": "New Addition",
    },
    {
        "assetId": "Desc_FF_BrassIngot_C",
        "category": "New FantisFactory Items",
        "vanillaName": "(New Mod Addition — Tier 3 Alloy Ingot)",
        "newName": "Brass Ingot",
        "descriptorPackagePath": "",
        "vanillaIconPath": "",
        "newIconStem": "T_Icon_BrassIngot_512",
        "status": "New Addition",
    },
    {
        "assetId": "Desc_FF_BoilerPlate_C",
        "category": "New FantisFactory Items",
        "vanillaName": "(New Mod Addition — Tier 3 Pressure Component)",
        "newName": "Boiler Plate",
        "descriptorPackagePath": "",
        "vanillaIconPath": "",
        "newIconStem": "T_Icon_BoilerPlate_512",
        "status": "New Addition",
    },
    {
        "assetId": "Desc_FF_Steam_C",
        "category": "New FantisFactory Items",
        "vanillaName": "(New Mod Addition — Tier 3 Pressurized Gas)",
        "newName": "High-Pressure Steam",
        "descriptorPackagePath": "",
        "vanillaIconPath": "",
        "newIconStem": "T_Icon_HighPressureSteam_512",
        "status": "New Addition",
    },
    {
        "assetId": "Desc_FF_SuperheatedSteam_C",
        "category": "New FantisFactory Items",
        "vanillaName": "(New Mod Addition — Tier 5+ High-Temp Gas)",
        "newName": "Superheated Steam",
        "descriptorPackagePath": "",
        "vanillaIconPath": "",
        "newIconStem": "T_Icon_SuperheatedSteam_512",
        "status": "New Addition",
    },
]


def index_local_new_pngs() -> dict[str, Path]:
    by_stem: dict[str, Path] = {}
    for p in sorted(EXPORTS_ROOT.rglob("*.png")):
        if "ui_icons_hc" in p.parts or "ui_icons_mono" in p.parts:
            continue
        by_stem[p.stem] = p
    return by_stem


def clean_ue_obj_path(ue_path: str | None) -> str:
    if not ue_path or ue_path == "None":
        return ""
    s = ue_path.strip()
    if " " in s and s.startswith("Texture2D "):
        s = s.split(" ", 1)[1].strip()
    return s


def prepare_manifest() -> int:
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    cpp = PROG_CPP_PATH.read_text(encoding="utf-8")
    const_map: dict[str, str] = {}
    for m in re.finditer(r'static\s+const\s+TCHAR\*\s+(k\w+)\s*=\s*TEXT\("([^"]+)"\)', cpp):
        const_map[m.group(1)] = m.group(2)

    en_us = json.loads(EN_US_PATH.read_text(encoding="utf-16"))
    en_by_cls = {c["ClassName"]: c for nc in en_us for c in nc.get("Classes", []) if c.get("ClassName")}

    lookup = enc.build_vanilla_lookup()
    fallback_log: list[tuple[str, str]] = []
    png_by_stem = index_local_new_pngs()

    records: list[dict[str, Any]] = []
    raw_items = enc.extract_brace_array_items(cpp, "kItemOverrides", const_map)
    for row in raw_items:
        if len(row) < 8:
            continue
        desc_path, new_name, abbrev, _desc, _mesh, small_ic, big_ic, label = row[:8]
        cid = enc.class_id_of(desc_path, label)
        if not cid.endswith("_C"):
            cid += "_C"

        vanilla_name = enc.resolve_vanilla_name(desc_path, label, lookup, fallback_log)

        if cid.startswith("MaterialDesc_"):
            cat = "Customizer Materials"
        elif cid.startswith("Desc_GolfCart") or cid == "Desc_CyberWagon_C":
            cat = "Vehicles & Carts"
        elif "Equipment" in (desc_path or "") or any(
            k in cid
            for k in (
                "Chainsaw", "Zipline", "Parachute", "JetPack", "HoverPack", "Hazmat", "Gasmask",
                "StunSpear", "ShockShank", "Stilts", "Miner", "ObjectScanner", "ResourceScanner",
                "CandyCane", "Snowball", "BoomBox", "ColorGun", "BuildGun",
            )
        ):
            cat = "Equipment & Tools"
        else:
            cat = "Resources & Parts"

        vc = en_by_cls.get(cid, {})
        v_icon = clean_ue_obj_path(vc.get("mPersistentBigIcon")) or clean_ue_obj_path(vc.get("mSmallIcon"))

        new_ic_ref = big_ic or small_ic or ""
        new_png_rel = ""
        if new_ic_ref:
            stem = new_ic_ref.split("/")[-1].split(".")[-1]
            if stem not in png_by_stem and stem.endswith("_256"):
                alt = stem[:-4] + "_512"
                if alt in png_by_stem:
                    stem = alt
            if stem in png_by_stem:
                new_png_rel = str(png_by_stem[stem].relative_to(REPO_ROOT))

        status = "Replaced" if new_ic_ref else "Vanilla Icon Kept"
        records.append({
            "assetId": cid,
            "category": cat,
            "vanillaName": vanilla_name,
            "newName": new_name or vanilla_name,
            "abbrev": abbrev or "",
            "descriptorPackagePath": desc_path or "",
            "vanillaIconPath": v_icon,
            "newIconPng": new_png_rel,
            "status": status,
        })

    for item in NEW_CUSTOM_ITEMS:
        stem = item["newIconStem"]
        new_png = png_by_stem.get(stem)
        if not new_png:
            raise RuntimeError(f"Missing PNG for custom item {item['assetId']}: {stem}")
        records.append({
            "assetId": item["assetId"],
            "category": item["category"],
            "vanillaName": item["vanillaName"],
            "newName": item["newName"],
            "abbrev": "",
            "descriptorPackagePath": "",
            "vanillaIconPath": "",
            "newIconPng": str(new_png.relative_to(REPO_ROOT)),
            "status": item["status"],
        })

    records.sort(key=lambda r: (CAT_RANK.get(r["category"], 999), r["vanillaName"].lower(), r["newName"].lower()))

    CATALOG_OUT_PATH.write_text(
        json.dumps({"count": len(records), "items": records}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    counts = Counter(r["status"] for r in records)
    print(f"Prepared {len(records)} item icon catalog entries -> {CATALOG_OUT_PATH}")
    print(f"  Status breakdown: {dict(counts)}")
    print(f"  With vanillaIconPath from en-US.json: {sum(1 for r in records if r['vanillaIconPath'])}")
    print(f"  With local newIconPng matched:        {sum(1 for r in records if r['newIconPng'])}")
    return 0


def make_square_tile(img: Image.Image, size: int = 96, pad: int = 6) -> Image.Image:
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    # Crop transparent border if almost full frame isn't blank
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    inner = size - 2 * pad
    scale = min(inner / max(1, img.width), inner / max(1, img.height))
    nw = max(1, int(round(img.width * scale)))
    nh = max(1, int(round(img.height * scale)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)

    tile = Image.new("RGBA", (size, size), (35, 32, 40, 255))
    draw = ImageDraw.Draw(tile)
    draw.rectangle([0, 0, size - 1, size - 1], outline=(78, 66, 94, 255), width=1)
    ox = (size - nw) // 2
    oy = (size - nh) // 2
    tile.alpha_composite(resized, (ox, oy))
    return tile


def decode_raw_to_image(raw_path: Path, width: int, height: int, fmt: str, bpp: int) -> Image.Image:
    data = raw_path.read_bytes()
    if bpp == 4:
        mode = "BGRA" if "B8G8R8A8" in fmt else "RGBA"
        img = Image.frombytes("RGBA", (width, height), data, "raw", mode)
        return img
    if bpp == 16 and "A32B32G32R32F" in fmt:
        import struct
        floats = struct.unpack(f"<{width * height * 4}f", data)
        px = bytearray(width * height * 4)
        for i in range(0, len(floats), 4):
            for c in range(4):
                v = max(0.0, min(1.0, floats[i + c])) ** (1.0 / 2.2 if c < 3 else 1.0)
                px[i + c] = int(round(v * 255.0))
        return Image.frombytes("RGBA", (width, height), bytes(px))
    if bpp == 8 and "FloatRGBA" in fmt:
        import numpy as np
        arr = np.frombuffer(data, dtype=np.float16).reshape((height, width, 4)).astype(np.float32)
        arr = np.clip(arr, 0.0, 1.0)
        arr[..., :3] = arr[..., :3] ** (1.0 / 2.2)
        return Image.fromarray((arr * 255.0).round().astype(np.uint8), "RGBA")
    if bpp == 1:
        return Image.frombytes("L", (width, height), data).convert("RGBA")
    raise RuntimeError(f"Unsupported decoded texture format: fmt={fmt} bpp={bpp} ({raw_path})")


def render_thumbs() -> int:
    if not CATALOG_OUT_PATH.exists():
        raise RuntimeError(f"Missing {CATALOG_OUT_PATH}; run --prepare-manifest first.")
    catalog = json.loads(CATALOG_OUT_PATH.read_text(encoding="utf-8"))
    raw_manifest_path = VANILLA_RAW_DIR / "manifest.json"
    if not raw_manifest_path.exists():
        raise RuntimeError(f"Missing {raw_manifest_path}; run FantisExtractor --export-icons first.")
    raw_manifest = json.loads(raw_manifest_path.read_text(encoding="utf-8"))
    raw_by_asset = {e["assetId"]: e for e in raw_manifest.get("icons", [])}

    THUMBS_OLD_DIR.mkdir(parents=True, exist_ok=True)
    THUMBS_NEW_DIR.mkdir(parents=True, exist_ok=True)

    old_rendered = 0
    new_rendered = 0
    old_missing = []
    new_missing = []

    for item in catalog["items"]:
        aid = item["assetId"]
        raw_entry = raw_by_asset.get(aid)
        if raw_entry and raw_entry.get("rawFile"):
            raw_file = VANILLA_RAW_DIR / raw_entry["rawFile"]
            img = decode_raw_to_image(
                raw_file,
                int(raw_entry["width"]),
                int(raw_entry["height"]),
                str(raw_entry["pixelFormat"]),
                int(raw_entry["bpp"]),
            )
            tile = make_square_tile(img, 96, 6)
            out_old = THUMBS_OLD_DIR / f"{aid}.png"
            tile.save(out_old, "PNG", optimize=True)
            item["thumbOld"] = str(out_old.relative_to(REPO_ROOT))
            old_rendered += 1
        else:
            item["thumbOld"] = ""
            if item["status"] != "New Addition":
                old_missing.append(aid)

        if item.get("newIconPng"):
            src = REPO_ROOT / item["newIconPng"]
            with Image.open(src) as im:
                tile = make_square_tile(im, 96, 6)
            out_new = THUMBS_NEW_DIR / f"{aid}.png"
            tile.save(out_new, "PNG", optimize=True)
            item["thumbNew"] = str(out_new.relative_to(REPO_ROOT))
            new_rendered += 1
        else:
            item["thumbNew"] = ""
            if item["status"] != "Vanilla Icon Kept":
                new_missing.append(aid)

    CATALOG_OUT_PATH.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Rendered thumbnails for {catalog['count']} items:")
    print(f"  Old (vanilla) thumbnails : {old_rendered} (missing among non-New: {len(old_missing)} -> {old_missing})")
    print(f"  New (fantasy) thumbnails : {new_rendered} (missing among Replaced/New: {len(new_missing)} -> {new_missing})")
    return 0


def build_xlsx() -> int:
    if not CATALOG_OUT_PATH.exists():
        raise RuntimeError(f"Missing {CATALOG_OUT_PATH}; run --prepare-manifest and --render-thumbs first.")
    catalog = json.loads(CATALOG_OUT_PATH.read_text(encoding="utf-8"))
    items = catalog["items"]

    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="2">
    <font><sz val="10"/><name val="Arial"/></font>
    <font><b/><sz val="10"/><color rgb="FFF7E8C8"/><name val="Arial"/></font>
  </fonts>
  <fills count="5">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF2E1A47"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFF5F5F5"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFF7F2FF"/></patternFill></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border>
      <left style="thin"><color rgb="FFDADCE0"/></left>
      <right style="thin"><color rgb="FFDADCE0"/></right>
      <top style="thin"><color rgb="FFDADCE0"/></top>
      <bottom style="thin"><color rgb="FFDADCE0"/></bottom>
      <diagonal/>
    </border>
  </borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="5">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="0" fillId="3" borderId="1" xfId="0" applyFill="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="0" fillId="4" borderId="1" xfId="0" applyFill="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
  </cellXfs>
</styleSheet>"""

    headers = [
        "Category",
        "Original Vanilla Name",
        "Old Icon (Vanilla)",
        "New FantisFactory Name",
        "New Icon (FantisFactory)",
        "Status",
        "Asset ID",
    ]
    col_letters = ["A", "B", "C", "D", "E", "F", "G"]
    col_widths = [24, 32, 16, 34, 16, 18, 34]

    sheet_rows_xml: list[str] = []
    hdr_cells = "".join(
        f'<c r="{col_letters[c]}1" s="1" t="inlineStr"><is><t>{xml_escape(h)}</t></is></c>'
        for c, h in enumerate(headers)
    )
    sheet_rows_xml.append(f'<row r="1" ht="30.0" customHeight="1">{hdr_cells}</row>')

    media_files: list[tuple[str, bytes]] = []
    media_by_path: dict[str, str] = {}
    drawing_anchors: list[str] = []
    pic_id = 0

    def register_image(img_rel: str) -> str:
        if img_rel not in media_by_path:
            idx = len(media_files) + 1
            mname = f"image{idx}.png"
            media_files.append((mname, (REPO_ROOT / img_rel).read_bytes()))
            media_by_path[img_rel] = f"rID{idx}"
        return media_by_path[img_rel]

    for idx_row, item in enumerate(items):
        r_num = idx_row + 2
        row0 = r_num - 1

        old_txt = ""
        if item.get("thumbOld"):
            rid = register_image(item["thumbOld"])
            pic_id += 1
            drawing_anchors.append(
                f'  <xdr:oneCellAnchor>'
                f'<xdr:from><xdr:col>2</xdr:col><xdr:colOff>76200</xdr:colOff><xdr:row>{row0}</xdr:row><xdr:rowOff>76200</xdr:rowOff></xdr:from>'
                f'<xdr:ext cx="914400" cy="914400"/>'
                f'<xdr:pic><xdr:nvPicPr><xdr:cNvPr id="{pic_id}" name="Old_{pic_id}"/><xdr:cNvPicPr><a:picLocks noChangeAspect="1"/></xdr:cNvPicPr></xdr:nvPicPr>'
                f'<xdr:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill>'
                f'<xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="914400" cy="914400"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr></xdr:pic>'
                f'<xdr:clientData/></xdr:oneCellAnchor>'
            )
        elif item["status"] == "New Addition":
            old_txt = "(New Mod Addition)"
        else:
            old_txt = "(No Vanilla Icon)"

        new_txt = ""
        if item.get("thumbNew"):
            rid = register_image(item["thumbNew"])
            pic_id += 1
            drawing_anchors.append(
                f'  <xdr:oneCellAnchor>'
                f'<xdr:from><xdr:col>4</xdr:col><xdr:colOff>76200</xdr:colOff><xdr:row>{row0}</xdr:row><xdr:rowOff>76200</xdr:rowOff></xdr:from>'
                f'<xdr:ext cx="914400" cy="914400"/>'
                f'<xdr:pic><xdr:nvPicPr><xdr:cNvPr id="{pic_id}" name="New_{pic_id}"/><xdr:cNvPicPr><a:picLocks noChangeAspect="1"/></xdr:cNvPicPr></xdr:nvPicPr>'
                f'<xdr:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill>'
                f'<xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="914400" cy="914400"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr></xdr:pic>'
                f'<xdr:clientData/></xdr:oneCellAnchor>'
            )
        elif item["status"] == "Vanilla Icon Kept":
            new_txt = "(Uses Vanilla Icon)"

        vals = [
            (item["category"], 2),
            (item["vanillaName"], 3),
            (old_txt, 2),
            (item["newName"], 4),
            (new_txt, 2),
            (item["status"], 2),
            (item["assetId"], 2),
        ]
        cells = []
        for c_idx, (val, st) in enumerate(vals):
            ref = f"{col_letters[c_idx]}{r_num}"
            if val:
                cells.append(f'<c r="{ref}" s="{st}" t="inlineStr"><is><t>{xml_escape(val)}</t></is></c>')
            else:
                cells.append(f'<c r="{ref}" s="{st}"/>')
        sheet_rows_xml.append(f'<row r="{r_num}" ht="84.0" customHeight="1">{"".join(cells)}</row>')

    cols_xml = "".join(f'<col min="{i+1}" max="{i+1}" width="{w}" customWidth="1"/>' for i, w in enumerate(col_widths))
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">\n'
        '  <sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>\n'
        f'  <cols>{cols_xml}</cols>\n'
        f'  <sheetData>{"".join(sheet_rows_xml)}</sheetData>\n'
        '  <drawing r:id="rID1"/>\n'
        '</worksheet>'
    )

    drawing_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">\n'
        + "\n".join(drawing_anchors)
        + "\n</xdr:wsDr>"
    )

    drawing_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(
            f'  <Relationship Id="rID{idx+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{mname}"/>'
            for idx, (mname, _b) in enumerate(media_files)
        )
        + "\n</Relationships>"
    )

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
  <Override PartName="/xl/drawings/drawing1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>
</Types>"""

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rID1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

    workbook_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Item_Icons" sheetId="1" r:id="rID1"/>
  </sheets>
</workbook>"""

    workbook_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rID1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rID2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

    sheet_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rID1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawing1.xml"/>
</Relationships>"""

    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(XLSX_OUT_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for mname, raw_png in media_files:
            zf.writestr(f"xl/media/{mname}", raw_png)
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        zf.writestr("xl/styles.xml", styles_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
        zf.writestr("xl/worksheets/_rels/sheet1.xml.rels", sheet_rels)
        zf.writestr("xl/drawings/drawing1.xml", drawing_xml)
        zf.writestr("xl/drawings/_rels/drawing1.xml.rels", drawing_rels)

    print(f"Built {XLSX_OUT_PATH} ({XLSX_OUT_PATH.stat().st_size:,} bytes): {len(items)} rows, {len(media_files)} unique PNGs, {pic_id} anchors.")
    return 0


def emit_format(sheet_id: int) -> int:
    catalog = json.loads(CATALOG_OUT_PATH.read_text(encoding="utf-8"))
    n_rows = int(catalog["count"])

    def hex_rgb(hx: str) -> dict[str, float]:
        h = hx.lstrip("#")
        return {"red": int(h[0:2], 16) / 255.0, "green": int(h[2:4], 16) / 255.0, "blue": int(h[4:6], 16) / 255.0}

    widths = [185, 240, 118, 250, 118, 145, 255]
    reqs: list[dict[str, Any]] = [
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet_id,
                    "gridProperties": {"frozenRowCount": 1},
                },
                "fields": "gridProperties.frozenRowCount",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": hex_rgb("#2E1A47"),
                        "textFormat": {"foregroundColor": hex_rgb("#F7E8C8"), "bold": True, "fontSize": 10},
                        "horizontalAlignment": "CENTER",
                        "verticalAlignment": "MIDDLE",
                        "wrapStrategy": "WRAP",
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,verticalAlignment,wrapStrategy)",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": 1, "endRowIndex": n_rows + 1, "startColumnIndex": 0, "endColumnIndex": 7},
                "cell": {"userEnteredFormat": {"verticalAlignment": "MIDDLE", "wrapStrategy": "WRAP"}},
                "fields": "userEnteredFormat(verticalAlignment,wrapStrategy)",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": 1, "endRowIndex": n_rows + 1, "startColumnIndex": 1, "endColumnIndex": 2},
                "cell": {"userEnteredFormat": {"backgroundColor": hex_rgb("#F5F5F5")}},
                "fields": "userEnteredFormat.backgroundColor",
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": 1, "endRowIndex": n_rows + 1, "startColumnIndex": 3, "endColumnIndex": 4},
                "cell": {"userEnteredFormat": {"backgroundColor": hex_rgb("#F7F2FF")}},
                "fields": "userEnteredFormat.backgroundColor",
            }
        },
        {
            "updateDimensionProperties": {
                "range": {"sheetId": sheet_id, "dimension": "ROWS", "startIndex": 1, "endIndex": n_rows + 1},
                "properties": {"pixelSize": 108},
                "fields": "pixelSize",
            }
        },
        *[
            {
                "updateDimensionProperties": {
                    "range": {"sheetId": sheet_id, "dimension": "COLUMNS", "startIndex": idx, "endIndex": idx + 1},
                    "properties": {"pixelSize": px},
                    "fields": "pixelSize",
                }
            }
            for idx, px in enumerate(widths)
        ],
        {
            "setBasicFilter": {
                "filter": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": n_rows + 1, "startColumnIndex": 0, "endColumnIndex": 7}}
            }
        },
    ]
    FORMAT_RAW_PATH.write_text(json.dumps({"requests": reqs}, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {FORMAT_RAW_PATH} for sheetId={sheet_id} ({n_rows} items).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build FantisFactory Item_Icons comparison spreadsheet.")
    parser.add_argument("--prepare-manifest", action="store_true")
    parser.add_argument("--render-thumbs", action="store_true")
    parser.add_argument("--build-xlsx", action="store_true")
    parser.add_argument("--emit-format", type=int, metavar="SHEET_ID")
    args = parser.parse_args()

    if args.prepare_manifest:
        return prepare_manifest()
    if args.render_thumbs:
        return render_thumbs()
    if args.build_xlsx:
        return build_xlsx()
    if args.emit_format is not None:
        return emit_format(args.emit_format)
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
