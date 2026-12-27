#!/usr/bin/env python3
"""Build Google Sheets breakdown & Nano Banana 3 production plan for FantisFactory presentations."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
INL_PATH = (
    REPO_ROOT
    / "FantisFactory"
    / "Source"
    / "FantisFactory"
    / "Private"
    / "UI"
    / "FantisSpireSlidesManifestGenerated.inl"
)
VO_MANIFEST_PATH = REPO_ROOT / "assets" / "audio" / "ada_vo" / "ada_vo_manifest.json"
CATALOG_PATH = REPO_ROOT / "docs" / "narrative" / "vanilla_ada_catalog.json"
OUT_DIR = REPO_ROOT / "build" / "presentation_sheet"

STYLE_ANCHOR_PREFIX = (
    "Medieval fantasy illuminated parchment manuscript and gilded arcane drafting table illustration, "
    "warm aged vellum paper (#F6EBD0), dark walnut ink outlines (#26180E), brushed antique brass and sun-gold filigree (#C8963E), "
    "crimson wax seals (#761818), subtle candlelight shadows, painterly storybook gouache & engraved technical ink aesthetic "
    "matching FantisFactory (Satisfactory medieval arcane mod). "
    "NO futuristic sci-fi, NO neon cyan/magenta tech grids, NO modern fonts, NO watermarks, 16:9 widescreen (1920x1080)."
)


def hex_to_rgb(hex_color: str) -> dict[str, float]:
    """Convert #RRGGBB hex string to Google Sheets API Color object."""
    h = hex_color.lstrip("#")
    return {
        "red": int(h[0:2], 16) / 255.0,
        "green": int(h[2:4], 16) / 255.0,
        "blue": int(h[4:6], 16) / 255.0,
    }


def parse_spire_inl(inl_path: Path) -> tuple[list[dict[str, Any]], dict[int, list[dict[str, Any]]], list[dict[str, Any]]]:
    """Parse GSlides, GSlideBeats_*, and GSubtitleRoutes from FantisSpireSlidesManifestGenerated.inl."""
    text = inl_path.read_text(encoding="utf-8")

    beats_by_slide: dict[int, list[dict[str, Any]]] = {}
    beat_block_re = re.compile(r"static const FFantisSlideBeatSpec GSlideBeats_(\d+)\[\] = \{(.*?)\n\t\};", re.S)
    beat_row_re = re.compile(
        r'TEXT\("([^"]+)"\),\s*([\d.]+)f,\s*([\d.]+)f,\s*([\d.]+)f,\s*([\d.]+)f,\s*'
        r"([\d.]+)f,\s*([\d.]+)f,\s*EFantisSlideAnimStyle::(\w+)"
    )
    for sid_str, body in beat_block_re.findall(text):
        sid = int(sid_str)
        rows = []
        for idx, m in enumerate(beat_row_re.finditer(body)):
            tex_path = m.group(1)
            tex_name = tex_path.split("/")[-1].split(".")[0]
            rows.append({
                "beat_idx": idx,
                "tex_path": tex_path,
                "tex_name": tex_name,
                "x": int(float(m.group(2))),
                "y": int(float(m.group(3))),
                "w": int(float(m.group(4))),
                "h": int(float(m.group(5))),
                "old_start_sec": float(m.group(6)),
                "anim_dur_sec": float(m.group(7)),
                "anim_style": m.group(8),
            })
        beats_by_slide[sid] = rows

    slides_block = re.search(r"static const FFantisSpireSlideSpec GSlides\[\] = \{(.*?)\n\t\};", text, re.S)
    if not slides_block:
        raise RuntimeError(f"Could not find GSlides[] in {inl_path}")
    slide_re = re.compile(
        r'\{\s*(\d+),\s*TEXT\("([^"]+)"\),\s*TEXT\("([^"]*)"\),\s*'
        r"([\d.]+)f,\s*([\d.]+)f,\s*([\d.]+)f,\s*([\d.]+)f,\s*"
        r"([\d.]+)f,\s*([\d.]+)f,\s*([\d.]+)f,\s*(true|false),"
    )
    slides: list[dict[str, Any]] = []
    for m in slide_re.finditer(slides_block.group(1)):
        slides.append({
            "slide_id": int(m.group(1)),
            "class_name": m.group(2),
            "hero_tex_path": m.group(3),
            "hero_tex_name": m.group(3).split("/")[-1].split(".")[0] if m.group(3) else "",
            "hero_x": int(float(m.group(4))),
            "hero_y": int(float(m.group(5))),
            "hero_w": int(float(m.group(6))),
            "hero_h": int(float(m.group(7))),
            "astrolabe_cx": int(float(m.group(8))),
            "astrolabe_cy": int(float(m.group(9))),
            "astrolabe_alpha": float(m.group(10)),
            "show_seal": m.group(11) == "true",
        })

    routes_block = re.search(r"static const FFantisSlideSubtitleRoute GSubtitleRoutes\[\] = \{(.*?)\n\t\};", text, re.S)
    if not routes_block:
        raise RuntimeError(f"Could not find GSubtitleRoutes[] in {inl_path}")
    route_re = re.compile(r'\{\s*TEXT\("([^"]+)"\),\s*(\d+),\s*(\d+),\s*(true|false),\s*([\d.]+)f\s*\}')
    routes: list[dict[str, Any]] = []
    for m in route_re.finditer(routes_block.group(1)):
        routes.append({
            "asset_name": m.group(1),
            "sub_idx": int(m.group(2)),
            "slide_id": int(m.group(3)),
            "is_slide_start": m.group(4) == "true",
            "old_slide_start_sec": float(m.group(5)),
        })

    if len(slides) != 21:
        raise RuntimeError(f"Expected 21 slides in {inl_path}, got {len(slides)}")
    if len(routes) != 43:
        raise RuntimeError(f"Expected 43 subtitle routes in {inl_path}, got {len(routes)}")
    return slides, beats_by_slide, routes


# Curated design specs & Nano Banana 3 prompts for every slide (SlideId 0..20)
SLIDE_PLANS: dict[int, dict[str, Any]] = {
    0: {
        "phase": "Phase 1",
        "priority": "MEDIUM (Retime Only)",
        "current_copy": (
            "Hero: T_FF_Slide_GuildCrest + rotating astrolabe.\n"
            "• TopBanner: THE ARCANE GUILD\n"
            "• BotBanner: THE GREAT WORK — PROGRESS PROCLAMATION\n"
            "• PhasePill: PHASE I  •  THE LOWER GALLERY"
        ),
        "changes": (
            "1. TIMING: Extend slide window from 3.89 s -> 6.74 s (+2.85 s) cleanly covering Seg 0.\n"
            "2. COPY: Copy already works cleanly for Aldric (no 'saving the realm'). Optionally change Bottom Banner to 'FIRST TRIBUTE CRADLE — ASCENDING' for sharper comedic match.\n"
            "3. ART: Can keep existing crest plate or replace hero emblem/plate with fresh Nano Banana 3 crest splash."
        ),
        "target_file": "plate_spire_p1_s0_splash.png (1920x1080) or T_FF_Slide_GuildCrest overlay",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Ceremonial illuminated title splash plate for Phase I of the Spire of Ascension. "
            "Central grand gilded brass emblem of an ornate wizard tower crowned by rotating astrolabe rings on warm aged parchment, "
            "faint blueprint schematic lines radiating outward, subtle warm ember glow in the lower corners. "
            "LEAVE generous clean quiet parchment margins across the top 14% and bottom 16% so title banners read cleanly without crowding. No text."
        ),
    },
    1: {
        "phase": "Phase 1",
        "priority": "HIGH (Retime + Scene/Topic Update)",
        "current_copy": (
            "• Header: TRIBUTE READY FOR ASCENSION! / PHASE I: THE LOWER GALLERY\n"
            "• Card Item0: Clockwork Framing (READY FOR ASCENSION)\n"
            "• Arrow -> Blueprint: plate_spire_p1_gallery.png (CONSTRUCTING: LOWER GALLERY)"
        ),
        "changes": (
            "1. TIMING: Old start 3.89 s (dur 10.50 s) -> New start 6.74 s (dur 13.75 s, +3.25 s). Retime arrow/blueprint beats to Seg 2 (+6.21 s).\n"
            "2. TOPIC SHIFT: Seg 1-2 no longer just announce 'Phase 1 Ready' — Aldric complains about groaning gears ('bog mud instead of tallow') while rival scryers gawk at his silhouette.\n"
            "3. ART / COPY: Update header/caption to match the groaning hoist & Lower Gallery silhouette startling rival mages across the valley; re-center beats cleanly."
        ),
        "target_file": "plate_spire_p1_s1_silhouette.png (1920x1080) or refreshed blueprint vignette",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Split architectural engraving & comedic vignette showing the colossal timber-and-stone base of the Spire of Ascension "
            "with heavy iron chain-hoist gears dripping thick dark bog mud instead of golden grease, while across a misty mountain ridge "
            "three tiny bewildered wizard silhouettes peer upward through brass telescopes in shock at the tower's massive shadow. "
            "Leave top 14% calm warm parchment for header banner and lower 12% clean for subtitle captions. No text."
        ),
    },
    2: {
        "phase": "Phase 1",
        "priority": "HIGH (Retime + Full Rework)",
        "current_copy": (
            "• Header: UPCOMING GUILD ARTS / TIERS III & IV — STEAM & HIGH CLOCKWORK\n"
            "• Ribbon: UNLOCKED WITHIN THE KEEP ONCE PHASE I IS SEALED\n"
            "• 4 Cards: Brass Steam Power, Conjured Timber, Clockwork Cogitators, And Much More!"
        ),
        "changes": (
            "1. TIMING: Old start 14.39 s (dur 14.29 s) -> New start 20.49 s (dur 13.13 s, +6.10 s shift!). Card beats must shift from +7.2s/+9.65s/+11.15s/+12.8s to ~0.4s..+7.45s (Seg 4 triggers at +7.45s!).\n"
            "2. TOPIC / ITEM FIX: Old slide previewed Tiers 3-4 upgrades; new Seg 3-4 depicts Lady Morwenna squinting in envy while Clockwork Framing & Wrought Iron Plates ascend!\n"
            "3. UPDATE CARDS: Show Lady Morwenna (envious rival archmage with jeweled opera glass) + Clockwork Framing + Wrought Iron Plate cards, or generate full Nano Banana 3 scene."
        ),
        "target_file": "plate_spire_p1_s2_morwenna.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Theatrical storybook parchment illumination of Lady Morwenna, a haughty aristocratic rival witch in emerald velvet robes, "
            "standing on a distant stone tower balcony squinting furiously through a jeweled gold-and-ruby opera glass toward Elderglen, "
            "while in the foreground parchment inset an engraved cargo cradle lifts ornate iron gears and forged wrought-iron plates skyward. "
            "Rich comedic facial expression, crisp ink hatching, leave top 14% and bottom 12% quiet parchment for UI headers/subtitles. No text."
        ),
    },
    3: {
        "phase": "Phase 1",
        "priority": "HIGH (Retime + Rework)",
        "current_copy": (
            "• Header: NEXT GRAND DUTY / PHASE II: SANCTUM SCAFFOLDING\n"
            "• 3 Req Rows: Clockwork Framing, Spire Framing Truss, Astral Astrolabe\n"
            "• Arrow -> Spire Phase 2 card + Plaque: CRAFT • AUTOMATE • EXPLORE • PROSPER"
        ),
        "changes": (
            "1. TIMING: Old start 28.68 s (dur 17.29 s) -> New start 33.62 s (dur 21.21 s, +4.94 s shift!). Plaque beat fires around Seg 7 (+15.93 s).\n"
            "2. COPY UPDATE: Seg 5-7 is hearth soot drifting onto Aldric's portrait easel, the upper ward proving Aldric's unmatched genius, and warning Apprentice to keep grime off the polished stonework.\n"
            "3. plaque/copy: Replace generic Craft/Automate/Explore/Prosper plaque with 'KEEP YOUR GRIME OFF MY STONEWORK' and showcase the portrait-easel soot joke."
        ),
        "target_file": "plate_spire_p1_s3_easel_soot.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Humorous illuminated manuscript scene inside Grand Archmage Aldric's velvet-draped High Sanctum: "
            "a pompous, freshly painted self-portrait of a silver-bearded Archmage on a gilded mahogany easel has a sudden dark smudge of greasy black hearth soot "
            "splattered across one cheek, beside a brass chalice and drafting compass, while out the tall gothic window the Phase II Spire rises cleanly into sunlight. "
            "Leave top 14% and bottom 14% clear warm parchment for title/plaque overlays. No text."
        ),
    },
    4: {
        "phase": "Phase 2",
        "priority": "MEDIUM (Retime Only)",
        "current_copy": (
            "Hero: T_FF_Slide_GuildCrest.\n"
            "• TopBanner: THE ARCANE GUILD\n"
            "• BotBanner: THE GREAT WORK — PROGRESS PROCLAMATION\n"
            "• PhasePill: PHASE II  •  SANCTUM SCAFFOLDING"
        ),
        "changes": (
            "1. TIMING: Old dur 3.93 s -> New dur 5.91 s (+1.98 s).\n"
            "2. OPTIONAL POLISH: Swap BotBanner from generic proclamation to 'SECOND TRIBUTE ASCENDING — MY ARCHITECTURAL VISION' to match Seg 0."
        ),
        "target_file": "plate_spire_p2_s0_splash.png (1920x1080) or reuse refreshed Guild Crest",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Ornate ceremonial title splash for Phase II (Sanctum Scaffolding). "
            "An illuminated architectural seal depicting tall stone buttresses, brass pulley wheels, and celestial compass arcs cradling a glowing skyward Spire, "
            "centered cleanly with wide calm parchment margins on top 14% and bottom 16% for banner plaques. No text."
        ),
    },
    5: {
        "phase": "Phase 2",
        "priority": "HIGH (Retime + Scene/Topic Update)",
        "current_copy": (
            "• Header: TRIBUTE READY FOR ASCENSION! / PHASE II: SANCTUM SCAFFOLDING\n"
            "• 3 Items: Clockwork Framing, Spire Framing Truss, Astral Astrolabe (all 'Offering Sealed')\n"
            "• Arrow -> Blueprint: plate_spire_p2_sanctum.png (LOCKING IN: SANCTUM SCAFFOLDING)"
        ),
        "changes": (
            "1. TIMING: Old start 3.93 s (dur 10.66 s) -> New start 5.91 s (dur 15.61 s, +1.98 s shift / +4.95 s longer!). Retime Seg 2 beats to +8.43 s.\n"
            "2. ITEM LIST FIX: Phase 2 VO names ONLY 'Spire Framing Trusses and Clockwork Framing' (Astral Astrolabe isn't mentioned here).\n"
            "3. VISUAL TOPIC: Seg 2 cuts directly to Aldric reclining beside his marble hearth, sipping from a goblet while recovering from the 'exhausting ordeal of watching you hammer'."
        ),
        "target_file": "plate_spire_p2_s1_marble_hearth.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Split-composition illuminated parchment illustration: on the right, architectural inked schematic of forged steel trusses "
            "and clockwork framing rising neatly up the Spire's timber scaffolding; on the left, an aristocratic mid-60s Archmage in deep crimson velvet robes "
            "lounging effortlessly on a velvet fainting couch beside a carved white marble fireplace hearth, cradling a golden chalice in serene exhaustion "
            "as tiny faint hammers clink in the distant valley window. Leave top 14% and bottom 12% open parchment. No text."
        ),
    },
    6: {
        "phase": "Phase 2",
        "priority": "HIGH (Retime + Full Rework)",
        "current_copy": (
            "• Header: UPCOMING GUILD ARTS / TIERS V & VI — ALCHEMY & AETHER-TECH\n"
            "• Ribbon: REST ASSURED — YOU ARE NOT WHOLLY HOPELESS\n"
            "• 4 Cards: Distilled Aether Spirits, Mithril Forging, Aether Wind Spires, And Much More!"
        ),
        "changes": (
            "1. TIMING: Old start 14.59 s (dur 21.96 s) -> New start 21.52 s (dur 22.20 s, +6.93 s shift!). Retime Ribbon (+7.08s -> Seg 4) and late reveals (+14.69s -> Seg 5) carefully.\n"
            "2. TOPIC SHIFT: Old slide showed Tier 5-6 machine cards + 'not wholly hopeless'; new Seg 3-5 is Lady Morwenna tripling capital warding-parchment prices drawing panicked circles, weeping into her sleeves as the brass collar locks above the clouds!\n"
            "3. REWRITE: Replace ribbon with 'MORWENNA'S PANICKED WARDING CIRCLES' and feature capital parchment inflation + towering brass collar art."
        ),
        "target_file": "plate_spire_p2_s2_parchment_panic.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Satirical illuminated illustration: inside a frantic wizard's tower study, a rival aristocratic sorceress weeps into her embroidered sleeves "
            "surrounded by towering, teetering stacks of expensive crimson-stamped warding parchment rolls and chalked protection circles glowing faintly gold, "
            "while through an arched window on the horizon a colossal gleaming brass Spire collar rises triumphantly above white storm clouds. "
            "Leave top 14% and bottom 12% clean aged vellum for banner typography. No text."
        ),
    },
    7: {
        "phase": "Phase 2",
        "priority": "HIGH (Retime + Rewrite)",
        "current_copy": (
            "• Header: NEXT GRAND DUTY / PHASE III: THE CITADEL CORE\n"
            "• 3 Req Rows: Spire Framing Truss, Clockwork Drive Engine, Celestial Gyroscope\n"
            "• Arrow -> Spire Phase 3 + Plaque: FOCUS ON OFFERINGS — MY FAITH SHALL DEEPEN"
        ),
        "changes": (
            "1. TIMING: Old start 36.55 s (dur 12.29 s) -> New start 43.72 s (dur 11.07 s, +7.17 s shift!). Plaque beat shifts from +5.26s -> +5.98s (Seg 7).\n"
            "2. COPY FIX: Remove 'MY FAITH SHALL DEEPEN' (old lore). Seg 6-7 is 'Keep the Stone Bloomeries fed while it climbs — idle smoke looks pathetic from this altitude' & 'take a tiny bow, then go mend that rattling pipe!'.\n"
            "3. VISUAL/PLAQUE: Show glowing Stone Bloomeries / tallow smoke stacks + rattling copper pipe gauge, and update plaque to 'KEEP THE BLOOMERIES FED — MEND THAT RATTLING PIPE!'."
        ),
        "target_file": "plate_spire_p2_s3_bloomeries_pipe.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Engraved mechanical parchment diagram & miniature painting: twin dwarven-craft Stone Bloomery furnaces roaring with bright golden hearth embers "
            "and thick orderly plumes rising alongside a steaming, slightly rattling riveted copper pipe with a wobbling pressure needle gauge; "
            "in the corner margin a gilded brass telescope points downward from a grand stone parapet. "
            "Leave top 14% and bottom 14% clean warm parchment for header and bottom plaque. No text."
        ),
    },
    8: {
        "phase": "Phase 3",
        "priority": "MEDIUM (Retime Only)",
        "current_copy": (
            "Hero: T_FF_Slide_GuildCrest.\n"
            "• TopBanner: THE ARCANE GUILD\n"
            "• BotBanner: THE GREAT WORK — PROGRESS PROCLAMATION\n"
            "• PhasePill: PHASE III  •  THE CITADEL CORE"
        ),
        "changes": (
            "1. TIMING: Old dur 4.17 s -> New dur 7.02 s (+2.85 s).\n"
            "2. OPTIONAL POLISH: Swap BotBanner to 'THIRD GRAND OFFERING — GLOWING WITH SPITE' to match Seg 0."
        ),
        "target_file": "plate_spire_p3_s0_splash.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Regal Phase III illuminated title splash: an intricate circular crimson-and-gold celestial alchemical seal "
            "framing the rising stone-and-brass Citadel Core of a towering Spire radiating proud golden spite-embers against dark walnut ink linework. "
            "Wide quiet parchment top 14% and bottom 16% margins for UI headers/banners. No text."
        ),
    },
    9: {
        "phase": "Phase 3",
        "priority": "HIGH (Retime + Rework)",
        "current_copy": (
            "• Header: TRIBUTE READY FOR ASCENSION! / PHASE III: THE CITADEL CORE\n"
            "• 3 Items: Spire Framing Truss, Clockwork Drive Engine, Celestial Gyroscope\n"
            "• Arrow -> Blueprint: plate_spire_p3_citadel.png (RAISING: THE CITADEL CORE)"
        ),
        "changes": (
            "1. TIMING: Old start 4.17 s (dur 10.38 s) -> New start 7.02 s (dur 14.65 s, +2.85 s shift / +4.27 s longer!). Arrow/Blueprint cues align to Seg 2 (+6.99 s).\n"
            "2. TOPIC/VISUAL: Seg 1-2 celebrates pistons & brass coils singing a hymn to Aldric while mocking Archmage Vaelen for claiming Elderglen held only 'wet moss and peat'.\n"
            "3. UPDATE: Replace generic 'Tribute Ready' vibe with gleaming brass coils & pistons contrasting Vaelen holding pathetic wet moss."
        ),
        "target_file": "plate_spire_p3_s1_vaelen_moss.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Split manuscript engraving: left half displays precision brass pistons, wound copper coils, and musical parchment stave-lines rising cleanly; "
            "right half shows an irritable rival elderly mage in damp peat-stained grey robes peering glumly at a clump of soggy green bog moss and peat bricks on a silver tray, "
            "while behind him looms the majestic brass-and-stone Spire Citadel Core. Quiet top 14% and bottom 12% parchment margins. No text."
        ),
    },
    10: {
        "phase": "Phase 3",
        "priority": "CRITICAL (Remove Badger Joke + Retime)",
        "current_copy": (
            "• Header: UPCOMING GUILD ARTS / TIERS VII & VIII — PERUSE THE KEEP GRIMOIRES\n"
            "• 4 Cards: Sky-Silver & Void-Shards, Arcane Hover Cloak, Clockwork Owl Familiars, Mana Core Reactors\n"
            "• Wax Stamp @ 8.90s: 'CLEAR ENOUGH FOR A CONJURED BADGER!'"
        ),
        "changes": (
            "1. CRITICAL LORE FIX: DELETE 'CLEAR ENOUGH FOR A CONJURED BADGER!' wax stamp (badger joke no longer exists in VO!).\n"
            "2. TIMING: Old start 14.55 s (dur 14.92 s) -> New start 21.67 s (dur 18.80 s, +7.12 s shift!). Stamp beat shifts to Seg 4 (+6.77 s) or Seg 5 (+11.74 s).\n"
            "3. NEW COPY / CARDS: Seg 3-5 praises Clockwork Drive Engines & Celestial Gyroscopes pouring skyward, then cuts to Aldric spilling candied figs laughing & threatening 'YOU WOULD STILL BE SCRUBBING STONE UNTIL AUTUMN' if a drop stains his brocade doublet. Make that the new wax stamp!"
        ),
        "target_file": "plate_spire_p3_s2_candied_figs.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Comedic parchment illumination: left inset shows intricate golden Clockwork Drive Engines and spinning Celestial Gyroscopes lifting skyward; "
            "right scene shows a delighted silver-bearded Archmage laughing triumphantly in an ornate crimson-and-gold brocade doublet, a silver dish of glazed candied figs "
            "tilted hazardously in one hand while he points menacingly at an immaculate velvet sleeve—strictly zero stains on the brocade! "
            "Leave bottom 15% clean for dramatic crimson wax stamp & quiet top 14% for header. No text."
        ),
    },
    11: {
        "phase": "Phase 3",
        "priority": "CRITICAL (Retime + Rewrite)",
        "current_copy": (
            "• Header: NEXT GRAND DUTY / PHASE IV: THE CELESTIAL CROWN\n"
            "• 2x2 Grid: Aether Flux Core, Astral Chronometer, Starfire Engine, Star-Matter Core\n"
            "• Plaque: 'EDIFYING GUILD CHRONICLES FOLLOW...'"
        ),
        "changes": (
            "1. CRITICAL FLOW FIX: Remove Plaque 'EDIFYING GUILD CHRONICLES FOLLOW...' (Chronicles slide no longer exists!).\n"
            "2. TIMING: Old start 29.47 s (dur 10.46 s) -> New start 40.47 s (dur 11.04 s, +11.00 s shift!).\n"
            "3. NEW VISUAL & COPY: Seg 6-7 contrasts the majestic mist-piercing Spire silhouette embarrassing mountain peaks against a flashback of the Apprentice clumsily swinging a Woodcutter's Axe toward their own kneecap! New plaque: 'FROM KNEE-STRIKING AXES TO ARCHITECT'S GRACE'."
        ),
        "target_file": "plate_spire_p3_s3_spire_vs_axe.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Dramatic contrast plate on warm illuminated parchment: sweeping landscape engraving of the towering Spire of Ascension "
            "piercing silver alpine clouds so tall it dwarfs nearby rugged mountain peaks into embarrassed shadows; in a circular brass medallion inset below left, "
            "a slapstick woodcut cameo of an oversized medieval Woodcutter's Axe narrowly missing a pair of leather greaves. "
            "Leave top 14% and bottom 14% clear parchment for banner and plaque. No text."
        ),
    },
    12: {
        "phase": "Phase 3",
        "priority": "CRITICAL (Remove 'Saving the Realm' Lore + Retime)",
        "current_copy": (
            "• Header: EDIFYING GUILD CHRONICLES / EXCEED THE AVERAGE!\n"
            "• Card 0: REALMWARD SALVATION — 'succeeds in saving the realm?'\n"
            "• Card 1: CONDUIT PRESSURE — balance pipes without flooding\n"
            "• Card 2: MIDNIGHT TALLOW — 'devotion to humankind!'\n"
            "• Plaque: TAKE HEART FROM YOUR PEERS — BEST OF LUCK IN PHASE IV"
        ),
        "changes": (
            "1. CRITICAL LORE PURGE: Completely DELETE 'REALMWARD SALVATION', 'saving the realm', and 'devotion to humankind!' — directly violates your rule.\n"
            "2. TIMING: Old start 39.93 s (dur 19.61 s) -> New start 51.51 s (dur 25.18 s, +11.58 s shift / +5.57 s longer!). Cards sync to Seg 8 (+0s), Seg 9 (+6.54s), Seg 10 (+12.33s), Seg 11 (+18.81s).\n"
            "3. COMPLETE REWRITE ('MASTER'S SEVERE ASSESSMENT'):\n"
            "   • Header: GRAND MASTER'S ASSESSMENT / HIGH CONCLAVE WATCHING\n"
            "   • Card 0 (+0.2s): ALMOST TOLERABLE — Wielding the Architect's Staff with passable competence.\n"
            "   • Card 1 (+6.5s): CROOKED EASTERN SEAM — Mend that slanting stone joint before Aldric's eye twitches.\n"
            "   • Card 2 (+12.3s): BRASS STEAM TURBINES — Roaring cleanly as the carriage clears the upper storm wards.\n"
            "   • Plaque (+18.8s): SOON THE HIGH CONCLAVE ADMITS WHO RULES THE CRAFT."
        ),
        "target_file": "plate_spire_p3_s4_high_conclave_verdict.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Grand triptych manuscript plate: left cameo shows an ornate glowing Architect's Staff beside a meticulously drafted masonry seam; "
            "center-right shows gleaming Brass Steam Turbines venting clean white steam through gilded storm-ward rings around the rising Spire; "
            "above in a distant marble gallery, tiny stunned Conclave councilors crane their necks straight upward in disbelief. "
            "Leave top 14% and bottom 14% open vellum for banner/plaque. No text."
        ),
    },
    13: {
        "phase": "Phase 4",
        "priority": "CRITICAL (Remove 'Blackout & Burnout' Joke + Retime)",
        "current_copy": (
            "Hero: T_FF_Slide_GuildCrest.\n"
            "• TopBanner: THE ARCANE GUILD\n"
            "• BotBanner: APPRENTICE'S BLACKOUT & BURNOUT PROCLAMATION\n"
            "• PhasePill: PHASE IV  •  THE CELESTIAL CROWN\n"
            "• Stamp @ 4.05s: — A LITTLE GUILD JEST —"
        ),
        "changes": (
            "1. CRITICAL COPY FIX: DELETE 'APPRENTICE'S BLACKOUT & BURNOUT PROCLAMATION' and '— A LITTLE GUILD JEST —' stamp (old ADA joke removed!).\n"
            "2. TIMING: Old dur 6.01 s -> New dur 11.82 s (+5.81 s!). Fits Seg 0 completely.\n"
            "3. NEW VISUAL & COPY: Seg 0 announces the FOURTH ASCENSION: Astral Chronometer Cores & Starfire Propulsion Engines soaring upward while you blink through coal dust!\n"
            "   • BotBanner: FOURTH ASCENSION — ASTRAL CORES & STARFIRE ENGINES\n"
            "   • Optional Stamp (+4.5s): BLINKING THROUGH COAL DUST"
        ),
        "target_file": "plate_spire_p4_s0_fourth_ascension.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Majestic Phase IV illuminated splash plate: golden Astral Chronometer gears and blazing brass-and-sapphire Starfire Propulsion Engines "
            "soaring upward toward an ethereal starry crown, drifting warm charcoal soot and golden embers swirling lazily across the lower foreground. "
            "Generous clean top 14% and bottom 16% parchment borders for ceremonial banners. No text."
        ),
    },
    14: {
        "phase": "Phase 4",
        "priority": "HIGH (Retime + Rewrite)",
        "current_copy": (
            "• Header: TRIBUTE READY FOR ASCENSION! / PHASE IV: THE CELESTIAL CROWN\n"
            "• 2x2 Grid: Aether Flux Core, Astral Chronometer, Starfire Engine, Star-Matter Core\n"
            "• Arrow -> Blueprint: plate_spire_p4_crown.png (CROWNING: THE CELESTIAL CROWN)"
        ),
        "changes": (
            "1. TIMING: Old start 6.01 s (dur 10.58 s) -> New start 11.82 s (dur 15.92 s, +5.81 s shift / +5.34 s longer!). Retime mid-slide reveal to Seg 2 (+7.69 s).\n"
            "2. TOPIC SHIFT: Seg 1-2 depicts FIVE CENTURIES of Conclave tradition cracking down the middle, and Vaelen swearing nobody could bind Void-Shard Ore & Sky-Silver without blowing up half a province!\n"
            "3. REWORK VISUAL/CARDS: Swap early tribute cards to show cracking ancient Conclave stone tablets + Void-Shard Ore & Sky-Silver safely harnessed around the Celestial Crown!"
        ),
        "target_file": "plate_spire_p4_s1_conclave_cracking.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Dramatic illuminated allegory: a monumental stone seal of the ancient High Conclave splitting cleanly down its center with glowing golden cracks, "
            "flanked on the right by glowing amethyst Void-Shard Ore crystals and silvery Sky-Silver ingots locked neatly inside shimmering brass containment rings—completely unexploded—while a tiny frowning rival mage peeks behind an alchemical blast shield. "
            "Clean top 14% and bottom 12% parchment margins. No text."
        ),
    },
    15: {
        "phase": "Phase 4",
        "priority": "CRITICAL (Remove Old Secrecy Quotes + Retime)",
        "current_copy": (
            "• Header: UPCOMING ASCENDANT ARTS / TIER IX — SOME LABORS BELONG TO GEARS & RUNES\n"
            "• Ribbon: SECRETS BEYOND MORTAL WIT...\n"
            "• 4 Cards with old subtitles: \"Far above your station\", \"Do not inquire\", \"Beyond mortal wit\", \"Trust Guild law\""
        ),
        "changes": (
            "1. CRITICAL COPY FIX: Remove all old paraphrased quotes ('Far above your station', 'Do not inquire', etc.) & old Tier 9 card framing.\n"
            "2. TIMING: Old start 16.59 s (dur 11.71 s) -> New start 27.74 s (dur 13.04 s, +11.15 s shift!). Card beats must match Seg 3 (+0s) and Seg 4 (+6.29s).\n"
            "3. NEW VISUAL & COPY: Seg 3-4 jokes that Aldric 'fully expected you to blow up at least two hills by midweek — what a pleasant surprise!' and claims his 'watchful eye carried the heavy burden of glaring sternly at your mistakes.' Show two intact green Elderglen hills + Aldric's glaring golden eye-seal!"
        ),
        "target_file": "plate_spire_p4_s2_two_hills_glare.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Witty illuminated manuscript diptych: on the left, a pastoral cartographic map of Elderglen proudly showing 'Hill I' and 'Hill II' completely intact and unexploded, "
            "marked with tiny brass surveyors' flags and a relieved wax checkmark; on the right, a stern yet comedic close-up emblem of an Archmage's arched eyebrow and glaring monocle framed by heavy stone drafting rules. "
            "Leave top 14% and bottom 12% quiet parchment for headers/banners. No text."
        ),
    },
    16: {
        "phase": "Phase 4",
        "priority": "CRITICAL (Remove 'All Will Be Well' Plaque + Retime)",
        "current_copy": (
            "• Header: NEXT GRAND DUTY / PHASE V: FINAL ASCENSION\n"
            "• 2x2 Cards: Star-Matter Core, Philosopher's Stone, Void Singularity, Reality Anchor\n"
            "• Arrow -> Phase 5 Blueprint + Plaque: 'ALL WILL BE WELL — PROVIDED YOU TEND YOUR DUTY'"
        ),
        "changes": (
            "1. CRITICAL COPY FIX: Replace plaque 'ALL WILL BE WELL — PROVIDED YOU TEND YOUR DUTY' (old ADA phrase).\n"
            "2. TIMING: Old start 28.30 s (dur 10.84 s) -> New start 40.78 s (dur 15.65 s, +12.48 s shift!). Arrow/Spire reveal shifts to Seg 6 (+8.25 s).\n"
            "3. NEW VISUAL & COPY: Seg 5-6 credits Aldric's piercing disapproval for untangled Conduit Lines, then shows the Spire climbing past storm thunderheads gleaming like a blade aimed straight at the Council's pride! Plaque: 'A BLADE AIMED AT THE COUNCIL'S PRIDE'."
        ),
        "target_file": "plate_spire_p4_s3_spire_blade.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Epic illuminated architectural plate: looking steeply upward through dark churning thunderclouds lit by lightning, "
            "the gilded spire-needle of the Phase IV/V Spire of Ascension pierces the storm canopy like a gleaming rapier blade aimed directly at a glowing golden celestial crest above, "
            "while neatly braided glowing copper-and-aether Conduit Lines run cleanly in razor-straight parallel down its lower flanks. "
            "Clean top 14% and bottom 14% parchment borders. No text."
        ),
    },
    17: {
        "phase": "Phase 4",
        "priority": "CRITICAL (Remove Old 3-Tip Counsel + Retime)",
        "current_copy": (
            "• Header: MASTER ALDRIC'S COUNSEL / HEED THESE PRECEPTS BEFORE THE FINAL RITE\n"
            "• Card 0: HOLD STEADY! (tribute lines flowing)\n"
            "• Card 1: DRAFT WITH FORESIGHT!\n"
            "• Card 2: THE ELEVENTH HOUR (Magnum Opus comes due)"
        ),
        "changes": (
            "1. CRITICAL COPY FIX: Delete all 3 old counsel cards (those lines were completely replaced in Seg 7-8!).\n"
            "2. TIMING: Old start 39.14 s (dur 10.15 s) -> New start 56.43 s (dur 13.85 s, +17.29 s shift!). Card beats must fit inside Seg 7 (+0s) and Seg 8 (+7.24s).\n"
            "3. NEW VISUAL & COPY: Seg 7-8 urges you to keep furnaces hotter ('Only one supreme phase separates me from absolute legend') and reveals Aldric commissioning a colossal **marble statue of himself** to celebrate!\n"
            "   • Card 0 (+0.3s): ONE SUPREME PHASE LEFT — Keep heads low and furnaces hotter.\n"
            "   • Card 1 (+7.2s): COMMEMORATIVE MONUMENT — Commissioning a heroic marble statue of Grand Archmage Aldric."
        ),
        "target_file": "plate_spire_p4_s4_marble_statue.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Satirical architectural blueprint & chisel-craft illustration: a grand sculptor's drafting parchment showing technical elevation lines "
            "for a towering heroic white Carrara marble statue of a smug, Dramatic Archmage in billowing wizard robes pointing majestically skyward from a gilded pedestal, "
            "surrounded by brass calipers, tiny marble dust puffs, and roaring furnace bellows along the lower border. "
            "Leave top 14% and bottom 12% clean parchment for titles/subtitles. No text."
        ),
    },
    18: {
        "phase": "Phase 5",
        "priority": "CRITICAL (Remove 'Realmward Salvation Charter' + Retime)",
        "current_copy": (
            "Hero: T_FF_Slide_AscensionCrest.\n"
            "• TopBanner: THE ARCANE GUILD — FINAL PROCLAMATION\n"
            "• BotBanner: PHASE V  •  THE MAGNUM OPUS\n"
            "• PhasePill: REALMWARD SALVATION CHARTER\n"
            "• Ribbon: NEWLY GILDED ILLUMINATIONS"
        ),
        "changes": (
            "1. CRITICAL LORE PURGE: DELETE 'REALMWARD SALVATION CHARTER' and 'NEWLY GILDED ILLUMINATIONS' (old ADA meta-joke!).\n"
            "2. TIMING: Old dur 6.93 s -> New dur 9.20 s (+2.27 s).\n"
            "3. NEW COPY & HERO ART: Seg 0 proclaims the FIFTH AND FINAL TRIBUTE: Astral Sigil Lattices & Grand Grimoire Nexuses climbing toward the waiting heavens!\n"
            "   • PhasePill: PHASE V  •  FINAL ASCENSION\n"
            "   • BotBanner: FIFTH & FINAL TRIBUTE — ASTRAL SIGIL LATTICES & NEXUSES\n"
            "   • Ribbon (+3.5s): THE WAITING HEAVENS BEHOLD MY TRIUMPH"
        ),
        "target_file": "plate_spire_p5_s0_final_splash.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Triumphant ceremonial Phase V title splash: an illuminated celestial Ascension Crest framed by interlocking golden Astral Sigil Lattices "
            "and floating gilded Grand Grimoire cubes ascending into radiant warm gold starlight on dark-rimmed aged vellum. "
            "Rich golden filigree and subtle celebratory hearth glow, keeping top 14% and bottom 16% calm parchment for UI banners. No text."
        ),
    },
    19: {
        "phase": "Phase 5",
        "priority": "CRITICAL (Rewrite Card Copy & Remove Old Stamp + Retime)",
        "current_copy": (
            "• Header: TIME TO MARVEL / YOUR FINAL OFFERING TO THE SPIRE OF ASCENSION\n"
            "• Card 0: THE GRANDEST DEED\n"
            "• Card 1: ONE HEARTBEAT\n"
            "• Wax Stamp @ 9.20s: 'SPLENDID — THAT IS PLENTY.'"
        ),
        "changes": (
            "1. CRITICAL COPY FIX: Delete 'ONE HEARTBEAT' & 'SPLENDID — THAT IS PLENTY.' stamp (old lines cut).\n"
            "2. TIMING: Old start 6.93 s (dur 11.41 s) -> New start 9.20 s (dur 14.48 s, +2.27 s shift!). Sync Card 0 to Seg 1 (+0s) and Card 1 to Seg 2 (+6.37s).\n"
            "3. NEW VISUAL & COPY: Seg 1-2 unveils Aldric's 40-year grudge — Vaelen mocking Aldric's dissertation on self-stirring cauldrons forty winters ago — proving every furnace, turbine, and conduit led straight to this glorious vengeance!\n"
            "   • Header: FORTY WINTERS IN THE MAKING / GLORIOUS VENGEANCE\n"
            "   • Card 0 (+0.3s): THE CAULDRON DISSERTATION — Four decades since Vaelen sneered at self-stirring brass ladles.\n"
            "   • Card 1 (+6.4s): EVERY FURNACE & CONDUIT — Forged across Elderglen strictly for this sweet payback."
        ),
        "target_file": "plate_spire_p5_s1_cauldron_vengeance.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Humorous yet grand illuminated manuscript plate: on the left, an ancient scorched and winter-frosted vellum treatise sketch of a tiny clockwork self-stirring bronze cauldron ladle annotated with furious red ink margin notes; "
            "on the right, exploding outward in triumphant majesty, an awe-inspiring schematic linking roaring furnaces, gleaming steam turbines, and humming golden conduits straight up to the towering Phase V Spire. "
            "Clean top 14% and bottom 12% parchment margins. No text."
        ),
    },
    20: {
        "phase": "Phase 5",
        "priority": "CRITICAL (Remove 'Realm Saved / Throw Lever' + Retime)",
        "current_copy": (
            "• Header: THE CHARTER CONCLUDES / THE REALM SHALL SOON BE SAVED!\n"
            "• Card 0: AUTOMATED TRANSMUTATION / 'do NOT meddle'\n"
            "• Card 1: THROW THE LEVER! / 'stars align'\n"
            "• Plaque @ 10.20s: 'REALMWARD SALVATION CHARTER — COMPLETE'"
        ),
        "changes": (
            "1. CRITICAL LORE PURGE: DELETE 'THE REALM SHALL SOON BE SAVED!', 'THROW THE LEVER!', and 'REALMWARD SALVATION CHARTER — COMPLETE'!\n"
            "2. TIMING: Old start 18.34 s (dur 14.19 s) -> New start 23.68 s (dur 19.85 s, +5.34 s shift / +5.66 s longer!). Sync Card 0 to Seg 3 (+0s), Card 1 to Seg 4 (+7.82s), Finale Plaque to Seg 5 (+13.20s).\n"
            "3. NEW VISUAL & COPY: Seg 3-5 showcases Aldric's pressed ceremonial robes, crystal wine flute, 16-page victory speech, the Apprentice relegated to a tiny 'dirt displacement footnote', and finally: 'HISTORY SPELLS GREATNESS WITH AN A!'\n"
            "   • Header: THE ARCHMAGE ASCENDS / PREPARATIONS COMPLETE\n"
            "   • Card 0 (+0.3s): SIXTEEN-PAGE VICTORY SPEECH — Ceremonial robes pressed & crystal flute filled.\n"
            "   • Card 1 (+7.8s): APPENDIX F: FOOTNOTE — A brisk credit regarding your dirt displacement & hauling.\n"
            "   • Plaque (+13.2s): HISTORY BEGINS SPELLING GREATNESS WITH AN 'A'!"
        ),
        "target_file": "plate_spire_p5_s2_sixteen_pages_A.png (1920x1080)",
        "nano_prompt": (
            f"{STYLE_ANCHOR_PREFIX} Grand triumphant finale illumination: on the left, pressed crimson-and-gold ceremonial Archmage robes draped beside a sparkling filled crystal champagne flute and a ridiculously thick 16-page gilded speech scroll tied in velvet ribbon; "
            "on the right, a magnifying brass monocle hovering over a tiny microscopic bottom-corner parchment footnote showing a muddy shovel and wheelbarrow, "
            "crowned above in the center by an opulent illuminated golden calligraphic initial capital letter filigree (pure ornament, avoid distracting modern letters or provide ornamental crest frame). "
            "Leave top 14% and bottom 14% open vellum for finale header & plaque. No extra text."
        ),
    },
}


# Beat-level mapping keyed by tex_name -> (slot_label, old_copy, new_copy, target_sub_offset_or_ratio, action)
# Where target_sub_idx is relative to the slide's subtitle list (`rel_sub_idx`, `delay_after_sub_sec`)
BEAT_UPDATES: dict[tuple[int, str], tuple[str, str, str, int, float, str]] = {
    # Slide 0 (Phase 1 Splash - Seg 0 @ +0.00s)
    (0, "T_FF_Slide_P1_S0_TopBanner"): ("Top Banner", "THE ARCANE GUILD", "THE ARCANE GUILD", 0, 0.00, "Retime Window Only"),
    (0, "T_FF_Slide_P1_S0_BotBanner"): ("Bottom Banner", "THE GREAT WORK — PROGRESS PROCLAMATION", "FIRST TRIBUTE CRADLE — ASCENDING", 0, 0.45, "Optional Copy Polish + New Art Option"),
    (0, "T_FF_Slide_P1_S0_PhasePill"): ("Phase Pill", "PHASE I • THE LOWER GALLERY", "PHASE I • THE LOWER GALLERY", 0, 0.85, "Retime"),

    # Slide 1 (Phase 1 S1 - Seg 1 @ +0.00s, Seg 2 @ +6.21s)
    (1, "T_FF_Slide_P1_S1_Header"): ("Header Banner", "TRIBUTE READY FOR ASCENSION! / PHASE I: THE LOWER GALLERY", "THE LOWER GALLERY ASCENDS / GREASED WITH BOG MUD?", 0, 0.00, "Rewrite Text + Retime"),
    (1, "T_FF_Slide_P1_S1_Item0"): ("Left Feature Card", "Clockwork Framing (READY FOR ASCENSION)", "Groaning Hoist Gears (Tallow, Not Bog Mud!)", 0, 0.35, "Update Card / Swap to NB3 Illustration"),
    (1, "T_FF_Slide_GildedArrow"): ("Connecting Arrow", "(Shared Gilded Arrow)", "(Shared Gilded Arrow)", 1, 0.00, "Retime to Seg 2 (+6.21s)"),
    (1, "T_FF_Slide_P1_S1_Blueprint"): ("Right Blueprint Box", "plate_spire_p1_gallery.png (CONSTRUCTING: LOWER GALLERY)", "Three Rival Scryers Startled by Silhouette", 1, 0.35, "New NB3 Vignette / Update Caption + Retime"),

    # Slide 2 (Phase 1 S2 - Seg 3 @ +0.00s, Seg 4 @ +7.45s)
    (2, "T_FF_Slide_P1_S2_Header"): ("Header Banner", "UPCOMING GUILD ARTS / TIERS III & IV — STEAM & HIGH CLOCKWORK", "HIGH SANCTUM ENVY / CLOCKWORK FRAMING & WROUGHT IRON", 0, 0.00, "Rewrite Header + Retime"),
    (2, "T_FF_Slide_P1_S2_Ribbon"): ("Sub-Header Ribbon", "UNLOCKED WITHIN THE KEEP ONCE PHASE I IS SEALED", "LADY MORWENNA SQUINTING THROUGH HER OPERA GLASS", 0, 0.55, "Rewrite Ribbon + New NB3 Art"),
    (2, "T_FF_Slide_P1_S2_Card0"): ("Card 0", "Brass Steam Power / Boilers & Turbines", "Lady Morwenna / Jeweled Opera Glass of Envy", 0, 2.20, "Replace Card Art/Text + Retime"),
    (2, "T_FF_Slide_P1_S2_Card1"): ("Card 1", "Conjured Timber / Automated Forestry", "Clockwork Framing / Ascending to Refinement", 1, 0.25, "Replace Card + Retime to Seg 4"),
    (2, "T_FF_Slide_P1_S2_Card2"): ("Card 2", "Clockwork Cogitators / Computing Matrices", "Wrought Iron Plate / Ascending to Refinement", 1, 1.45, "Replace Card + Retime to Seg 4"),
    (2, "T_FF_Slide_P1_S2_Card3"): ("Card 3", "And Much More! / Explore Keep Grimoires", "Spire Upper Ward / True Arcane Refinement", 1, 2.65, "Replace Card + Retime to Seg 4"),

    # Slide 3 (Phase 1 S3 - Seg 5 @ +0.00s, Seg 6 @ +8.33s, Seg 7 @ +15.93s)
    (3, "T_FF_Slide_P1_S3_Header"): ("Header Banner", "NEXT GRAND DUTY / PHASE II: SANCTUM SCAFFOLDING", "HIGH SANCTUM SANCTUARY / MIND MY PORTRAIT EASEL!", 0, 0.00, "Rewrite Header + Retime"),
    (3, "T_FF_Slide_P1_S3_Req0"): ("Row Card 0", "Clockwork Framing / Forged Timber & Iron Chassis", "HEARTH SOOT ALERT — Smudge on Aldric's Portrait Easel!", 0, 0.45, "Rewrite Copy + NB3 Easel Soot Art"),
    (3, "T_FF_Slide_P1_S3_Req1"): ("Row Card 1", "Spire Framing Truss / Crucible-Steel Latticework", "UPPER WARD BOUND — Proving My Uncontained Genius", 1, 0.35, "Rewrite Copy + Retime to Seg 6"),
    (3, "T_FF_Slide_P1_S3_Req2"): ("Row Card 2", "Astral Astrolabe / Celestial Brass Gyro-Instrument", "POLISHED STONEWORK — Keep Your Grime Far Away", 2, 0.20, "Rewrite Copy + Retime to Seg 7"),
    (3, "T_FF_Slide_GildedArrow"): ("Connecting Arrow", "(Shared Gilded Arrow)", "(Shared Gilded Arrow)", 1, 0.00, "Retime to Seg 6 (+8.33s)"),
    (3, "T_FF_Slide_P1_S3_Spire"): ("Right Feature Card", "SPIRE OF ASCENSION / PHASE II OBJECTIVE", "UPPER WARD / STAND CLEAR & LOOK IMPRESSED", 1, 0.45, "Update Copy + Retime"),
    (3, "T_FF_Slide_P1_S3_Plaque"): ("Bottom Plaque", "CRAFT • AUTOMATE • EXPLORE • PROSPER", "KEEP YOUR GRIME OFF MY POLISHED STONEWORK", 2, 0.80, "Rewrite Plaque + Retime to Seg 7"),

    # Slide 4 (Phase 2 Splash - Seg 0 @ +0.00s)
    (4, "T_FF_Slide_P2_S0_TopBanner"): ("Top Banner", "THE ARCANE GUILD", "THE ARCANE GUILD", 0, 0.00, "Retime Window Only"),
    (4, "T_FF_Slide_P2_S0_BotBanner"): ("Bottom Banner", "THE GREAT WORK — PROGRESS PROCLAMATION", "SECOND SHIPMENT — IMMACULATE ARCHITECTURAL VISION", 0, 0.40, "Optional Copy Polish"),
    (4, "T_FF_Slide_P2_S0_PhasePill"): ("Phase Pill", "PHASE II • SANCTUM SCAFFOLDING", "PHASE II • SANCTUM SCAFFOLDING", 0, 0.75, "Retime"),

    # Slide 5 (Phase 2 S1 - Seg 1 @ +0.00s, Seg 2 @ +8.43s)
    (5, "T_FF_Slide_P2_S1_Header"): ("Header Banner", "TRIBUTE READY FOR ASCENSION! / PHASE II: SANCTUM SCAFFOLDING", "SANCTUM SCAFFOLDING / APPRECIATING REAL NOBILITY", 0, 0.00, "Rewrite Header + Retime"),
    (5, "T_FF_Slide_P2_S1_Item0"): ("Row Card 0", "Clockwork Framing / Offering Sealed", "Spire Framing Trusses / Accepted Gracefully", 0, 0.35, "Keep/Update Copy"),
    (5, "T_FF_Slide_P2_S1_Item1"): ("Row Card 1", "Spire Framing Truss / Offering Sealed", "Clockwork Framing / Ascending Smoothly", 0, 0.90, "Keep/Update Copy"),
    (5, "T_FF_Slide_P2_S1_Item2"): ("Row Card 2", "Astral Astrolabe / Offering Sealed", "Exhausting Ordeal: Reclining Beside My Marble Hearth", 1, 0.30, "Replace Item 2 -> Marble Hearth Vignette"),
    (5, "T_FF_Slide_GildedArrow"): ("Connecting Arrow", "(Shared Gilded Arrow)", "(Shared Gilded Arrow)", 1, 0.00, "Retime to Seg 2 (+8.43s)"),
    (5, "T_FF_Slide_P2_S1_Blueprint"): ("Right Blueprint Box", "plate_spire_p2_sanctum.png (LOCKING IN: SANCTUM SCAFFOLDING)", "Aldric Reclining Beside Marble Hearth (Watching You Hammer)", 1, 0.45, "Swap/Add NB3 Marble Hearth Art + Retime"),

    # Slide 6 (Phase 2 S2 - Seg 3 @ +0.00s, Seg 4 @ +7.08s, Seg 5 @ +14.69s)
    (6, "T_FF_Slide_P2_S2_Header"): ("Header Banner", "UPCOMING GUILD ARTS / TIERS V & VI — ALCHEMY & AETHER-TECH", "CAPITAL PARCHMENT PANIC / MORWENNA'S SLEEVES", 0, 0.00, "Rewrite Header + Retime"),
    (6, "T_FF_Slide_P2_S2_Ribbon"): ("Sub-Header Ribbon", "REST ASSURED — YOU ARE NOT WHOLLY HOPELESS", "WARDING PARCHMENT PRICES TRIPLED IN THE CAPITAL", 0, 0.65, "Rewrite Ribbon + Retime to Seg 3"),
    (6, "T_FF_Slide_P2_S2_Card0"): ("Card 0", "Distilled Aether Spirits / Alchemical Refining", "Panicked Protection Circles / Drawing Nonstop", 0, 2.50, "Replace Art/Copy + Retime to Seg 3"),
    (6, "T_FF_Slide_P2_S2_Card1"): ("Card 1", "Mithril Forging / Pressurized Metallurgy", "Vulgarly Colossal / Out in Elderglen", 1, 0.35, "Replace Art/Copy + Retime to Seg 4"),
    (6, "T_FF_Slide_P2_S2_Card2"): ("Card 2", "Aether Wind Spires / High-Altitude Power", "Towering Brass Collar / Locking Above Clouds", 2, 0.35, "Replace Art/Copy + Retime to Seg 5"),
    (6, "T_FF_Slide_P2_S2_Card3"): ("Card 3", "And Much More! / Grand Railways & Skiffs", "Lady Morwenna / Weeping Into Her Sleeves", 2, 2.20, "Replace Art/Copy + Retime to Seg 5"),

    # Slide 7 (Phase 2 S3 - Seg 6 @ +0.00s, Seg 7 @ +5.98s)
    (7, "T_FF_Slide_P2_S3_Header"): ("Header Banner", "NEXT GRAND DUTY / PHASE III: THE CITADEL CORE", "STILL CLIMBING / FEED THOSE BLOOMERIES!", 0, 0.00, "Rewrite Header + Retime"),
    (7, "T_FF_Slide_P2_S3_Req0"): ("Row Card 0", "Spire Framing Truss / Crucible-Steel Latticework", "STONE BLOOMERIES — Keep Hearth Coals Burning!", 0, 0.35, "Replace Copy + Retime"),
    (7, "T_FF_Slide_P2_S3_Req1"): ("Row Card 1", "Clockwork Drive Engine / Twin-Piston Mithril Core", "IDLE SMOKE CHECK — Looks Pathetic From Up Here", 0, 1.35, "Replace Copy + Retime"),
    (7, "T_FF_Slide_P2_S3_Req2"): ("Row Card 2", "Celestial Gyroscope / Sun-Gold Astral Harmonizer", "RATTLING COPPER PIPE — Mend Before I Notice", 1, 0.35, "Replace Copy + Retime to Seg 7"),
    (7, "T_FF_Slide_GildedArrow"): ("Connecting Arrow", "(Shared Gilded Arrow)", "(Shared Gilded Arrow)", 1, 0.00, "Retime to Seg 7 (+5.98s)"),
    (7, "T_FF_Slide_P2_S3_Spire"): ("Right Feature Card", "SPIRE OF ASCENSION / Crown the Citadel Core", "TAKE A TINY BOW — Then Back to Work!", 1, 0.45, "Replace Copy + Retime to Seg 7"),
    (7, "T_FF_Slide_P2_S3_Plaque"): ("Bottom Plaque", "FOCUS ON OFFERINGS — MY FAITH SHALL DEEPEN", "KEEP BLOOMERIES FED — MEND THAT RATTLING PIPE", 1, 1.80, "CRITICAL: Remove 'Faith' Text + Retime"),

    # Slide 8 (Phase 3 Splash - Seg 0 @ +0.00s)
    (8, "T_FF_Slide_P3_S0_TopBanner"): ("Top Banner", "THE ARCANE GUILD", "THE ARCANE GUILD", 0, 0.00, "Retime Window Only"),
    (8, "T_FF_Slide_P3_S0_BotBanner"): ("Bottom Banner", "THE GREAT WORK — PROGRESS PROCLAMATION", "THIRD GRAND OFFERING — GLOWING WITH SPITE", 0, 0.45, "Optional Copy Polish"),
    (8, "T_FF_Slide_P3_S0_PhasePill"): ("Phase Pill", "PHASE III • THE CITADEL CORE", "PHASE III • THE CITADEL CORE", 0, 0.85, "Retime"),

    # Slide 9 (Phase 3 S1 - Seg 1 @ +0.00s, Seg 2 @ +6.99s)
    (9, "T_FF_Slide_P3_S1_Header"): ("Header Banner", "TRIBUTE READY FOR ASCENSION! / PHASE III: THE CITADEL CORE", "UNRIVALED MASTERY / WET MOSS & PEAT INDEED!", 0, 0.00, "Rewrite Header + Retime"),
    (9, "T_FF_Slide_P3_S1_Item0"): ("Row Card 0", "Spire Framing Truss / Offering Sealed", "Clanking Pistons / Hymn to My Genius", 0, 0.35, "Update Copy"),
    (9, "T_FF_Slide_P3_S1_Item1"): ("Row Card 1", "Clockwork Drive Engine / Offering Sealed", "Humming Brass Coils / Pure Arcane Mastery", 0, 1.15, "Update Copy"),
    (9, "T_FF_Slide_P3_S1_Item2"): ("Row Card 2", "Celestial Gyroscope / Offering Sealed", "Vaelen's Claim: 'Nothing But Wet Moss & Peat'", 1, 0.35, "Update Copy -> Seg 2 (+6.99s)"),
    (9, "T_FF_Slide_GildedArrow"): ("Connecting Arrow", "(Shared Gilded Arrow)", "(Shared Gilded Arrow)", 1, 0.00, "Retime to Seg 2 (+6.99s)"),
    (9, "T_FF_Slide_P3_S1_Blueprint"): ("Right Blueprint Box", "plate_spire_p3_citadel.png (RAISING: THE CITADEL CORE)", "NB3 Vignette: Vaelen Glumly Staring at Wet Moss vs Citadel Core", 1, 0.45, "New NB3 Vignette + Retime"),

    # Slide 10 (Phase 3 S2 - Seg 3 @ +0.00s, Seg 4 @ +6.77s, Seg 5 @ +11.74s)
    (10, "T_FF_Slide_P3_S2_Header"): ("Header Banner", "UPCOMING GUILD ARTS / TIERS VII & VIII — KEEP GRIMOIRES", "TRIBUTE TO AN EMPEROR / MIND THE CANDIED FIGS!", 0, 0.00, "Rewrite Header + Retime"),
    (10, "T_FF_Slide_P3_S2_Card0"): ("Card 0", "Sky-Silver & Void-Shards / High-Arcane Refining", "Clockwork Drive Engines / Pouring Skyward", 0, 0.50, "Replace Item/Copy (Match Seg 3)"),
    (10, "T_FF_Slide_P3_S2_Card1"): ("Card 1", "Arcane Hover Cloak / Ley-Line Flight", "Celestial Gyroscopes / Imperial Tribute", 0, 1.80, "Replace Item/Copy (Match Seg 3)"),
    (10, "T_FF_Slide_P3_S2_Card2"): ("Card 2", "Clockwork Owl Familiars / Aerial Couriers", "Candied Figs / Nearly Spilled Laughing", 1, 0.35, "New NB3 Art/Copy + Retime to Seg 4"),
    (10, "T_FF_Slide_P3_S2_Card3"): ("Card 3", "Mana Core Reactors / Void-Shard Energy", "Brocade Doublet / Clean — Or Scrub Until Autumn", 2, 0.35, "New NB3 Art/Copy + Retime to Seg 5"),
    (10, "T_FF_Slide_P3_S2_Stamp"): ("Wax Stamp Slam", "CLEAR ENOUGH FOR A CONJURED BADGER!", "NO STAINS ON MY BROCADE DOUBLET!", 2, 1.80, "CRITICAL: Remove Badger Text + Retime"),

    # Slide 11 (Phase 3 S3 - Seg 6 @ +0.00s, Seg 7 @ +6.53s)
    (11, "T_FF_Slide_P3_S3_Header"): ("Header Banner", "NEXT GRAND DUTY / PHASE IV: THE CELESTIAL CROWN", "PIERCING THE MIST / EMBARRASSING THE MOUNTAINS", 0, 0.00, "Rewrite Header + Retime"),
    (11, "T_FF_Slide_P3_S3_Req0"): ("Grid Card TL", "Aether Flux Core", "Spire Silhouette (Piercing the Mist)", 0, 0.30, "Update to Spire Silhouette/Mountain Motif"),
    (11, "T_FF_Slide_P3_S3_Req1"): ("Grid Card TR", "Astral Chronometer", "Mountain Peaks (Properly Embarrassed)", 0, 1.10, "Update Copy"),
    (11, "T_FF_Slide_P3_S3_Req2"): ("Grid Card BL", "Starfire Engine", "Woodcutter's Axe (Early Clumsy Swings)", 1, 0.25, "Update to Axe Icon/Joke -> Seg 7 (+6.53s)"),
    (11, "T_FF_Slide_P3_S3_Req3"): ("Grid Card BR", "Star-Matter Core", "Your Kneecap (Barely Spared)", 1, 1.15, "Update Copy -> Seg 7"),
    (11, "T_FF_Slide_GildedArrow"): ("Connecting Arrow", "(Shared Gilded Arrow)", "(Shared Gilded Arrow)", 1, 0.00, "Retime to Seg 7 (+6.53s)"),
    (11, "T_FF_Slide_P3_S3_Spire"): ("Right Spire Card", "SPIRE OF ASCENSION / Prepare Void-Shards & Astral Ore", "SPIRE VS MOUNTAINS — Clearly Superior Height", 0, 2.20, "Update Copy + Retime"),
    (11, "T_FF_Slide_P3_S3_Plaque"): ("Bottom Plaque", "EDIFYING GUILD CHRONICLES FOLLOW...", "FROM WOODCUTTER'S AXE TO HIGH CONCLAVE ENVY", 1, 2.00, "CRITICAL: Remove Chronicles Lead-in"),

    # Slide 12 (Phase 3 S4 - Seg 8 @ +0.00s, Seg 9 @ +6.54s, Seg 10 @ +12.33s, Seg 11 @ +18.81s)
    (12, "T_FF_Slide_P3_S4_Header"): ("Header Banner", "EDIFYING GUILD CHRONICLES / EXCEED THE AVERAGE!", "MASTER'S SEVERE ASSESSMENT / HIGH CONCLAVE WATCHING", 0, 0.00, "CRITICAL: Remove Chronicles Title + Retime"),
    (12, "T_FF_Slide_P3_S4_Card0"): ("Row Card 0", "REALMWARD SALVATION — average apprentice succeeds in saving the realm?", "ALMOST TOLERABLE — Passable grip on your Architect's Staff.", 0, 0.35, "CRITICAL PURGE: Rewrite Copy + NB3"),
    (12, "T_FF_Slide_P3_S4_Card1"): ("Row Card 1", "CONDUIT PRESSURE — Balances pipe pressure without flooding!", "CROOKED EASTERN SEAM — Mend that joint before my eye twitches!", 1, 0.35, "Rewrite Copy + Retime to Seg 9 (+6.54s)"),
    (12, "T_FF_Slide_P3_S4_Card2"): ("Row Card 2", "MIDNIGHT TALLOW — devotion to humankind!", "BRASS STEAM TURBINES — Roaring cleanly through upper storm wards.", 2, 0.35, "CRITICAL PURGE: Remove Humankind + Retime to Seg 10"),
    (12, "T_FF_Slide_P3_S4_Plaque"): ("Bottom Plaque", "TAKE HEART FROM YOUR PEERS — BEST OF LUCK IN PHASE IV", "SOON THE HIGH CONCLAVE ADMITS WHO RULES THE CRAFT", 3, 0.45, "Rewrite Plaque + Retime to Seg 11 (+18.81s)"),

    # Slide 13 (Phase 4 Splash - Seg 0 @ +0.00s)
    (13, "T_FF_Slide_P4_S0_TopBanner"): ("Top Banner", "THE ARCANE GUILD", "THE ARCANE GUILD — FOURTH ASCENSION", 0, 0.00, "Retime Window (now 11.82s!)"),
    (13, "T_FF_Slide_P4_S0_BotBanner"): ("Bottom Banner", "APPRENTICE'S BLACKOUT & BURNOUT PROCLAMATION", "ASTRAL CHRONOMETERS & STARFIRE ENGINES SOARING", 0, 0.50, "CRITICAL: Remove Blackout Joke"),
    (13, "T_FF_Slide_P4_S0_PhasePill"): ("Phase Pill", "PHASE IV • THE CELESTIAL CROWN", "PHASE IV • THE CELESTIAL CROWN", 0, 0.90, "Retime"),
    (13, "T_FF_Slide_P4_S0_Stamp"): ("Wax Stamp Slam", "— A LITTLE GUILD JEST —", "BLINKING THROUGH COAL DUST!", 0, 5.20, "CRITICAL: Replace Guild Jest Stamp + Retime"),

    # Slide 14 (Phase 4 S1 - Seg 1 @ +0.00s, Seg 2 @ +7.69s)
    (14, "T_FF_Slide_P4_S1_Header"): ("Header Banner", "TRIBUTE READY FOR ASCENSION! / PHASE IV: THE CELESTIAL CROWN", "FIVE CENTURIES CRACKING / VAELEN PROVED WRONG", 0, 0.00, "Rewrite Header + Retime (+5.81s)"),
    (14, "T_FF_Slide_P4_S1_Item0"): ("Grid Card TL", "Aether Flux Core", "Conclave Tradition (Cracking Down the Middle)", 0, 0.35, "Update Copy / NB3 Plate"),
    (14, "T_FF_Slide_P4_S1_Item1"): ("Grid Card TR", "Astral Chronometer", "Tremor Underfoot (Historic Seismic Shift)", 0, 1.35, "Update Copy"),
    (14, "T_FF_Slide_P4_S1_Item2"): ("Grid Card BL", "Starfire Engine", "Void-Shard Ore (Bound Without Explosion!)", 1, 0.35, "Update Copy + Retime to Seg 2 (+7.69s)"),
    (14, "T_FF_Slide_P4_S1_Item3"): ("Grid Card BR", "Star-Matter Core", "Sky-Silver Ingots (Continuous Automated Craft)", 1, 1.45, "Update Copy + Retime to Seg 2"),
    (14, "T_FF_Slide_GildedArrow"): ("Connecting Arrow", "(Shared Gilded Arrow)", "(Shared Gilded Arrow)", 1, 0.00, "Retime to Seg 2 (+7.69s)"),
    (14, "T_FF_Slide_P4_S1_Blueprint"): ("Right Blueprint Box", "plate_spire_p4_crown.png (CROWNING: THE CELESTIAL CROWN)", "Vaelen's Blast Shield Unneeded (Half a Province Unexploded)", 1, 2.20, "New NB3 Vignette/Caption + Retime"),

    # Slide 15 (Phase 4 S2 - Seg 3 @ +0.00s, Seg 4 @ +6.29s)
    (15, "T_FF_Slide_P4_S2_Header"): ("Header Banner", "UPCOMING ASCENDANT ARTS / TIER IX — GEARS & RUNES", "PLEASANT SURPRISE / TWO HILLS STILL INTACT", 0, 0.00, "CRITICAL: Remove Old Copy + Retime"),
    (15, "T_FF_Slide_P4_S2_Ribbon"): ("Sub-Header Ribbon", "SECRETS BEYOND MORTAL WIT — TRUST MY COUNSEL & GUILD LAW", "EXPECTED TWO EXPLODED HILLS BY MIDWEEK — WELL DONE!", 0, 0.50, "CRITICAL: Remove Secrecy Ribbon"),
    (15, "T_FF_Slide_P4_S2_Card0"): ("Card 0", "Arcane Transmutation / \"Far above your station\"", "Elderglen Hill I / Still Standing Unexploded", 0, 1.25, "CRITICAL: Replace Copy & Art"),
    (15, "T_FF_Slide_P4_S2_Card1"): ("Card 1", "Philosopher's Stone / \"Do not inquire\"", "Elderglen Hill II / No Crater Yet!", 0, 2.35, "CRITICAL: Replace Copy & Art"),
    (15, "T_FF_Slide_P4_S2_Card2"): ("Card 2", "Singularity Forge / \"Beyond mortal wit\"", "My Watchful Eye / Heavy Burden of Glaring", 1, 0.35, "CRITICAL: Replace Copy + Retime to Seg 4"),
    (15, "T_FF_Slide_P4_S2_Card3"): ("Card 3", "Astral Gateways / \"Trust Guild law\"", "Stern Disapproval / Fixing Your Mistakes", 1, 1.85, "CRITICAL: Replace Copy + Retime to Seg 4"),

    # Slide 16 (Phase 4 S3 - Seg 5 @ +0.00s, Seg 6 @ +8.25s)
    (16, "T_FF_Slide_P4_S3_Header"): ("Header Banner", "NEXT GRAND DUTY / PHASE V: FINAL ASCENSION", "ABOVE THE THUNDERHEADS / A BLADE AT COUNCIL PRIDE", 0, 0.00, "Rewrite Header + Retime (+12.48s)"),
    (16, "T_FF_Slide_P4_S3_Req0"): ("Grid Card TL", "Star-Matter Core", "Piercing Disapproval (From High Sanctum)", 0, 0.35, "Update Copy"),
    (16, "T_FF_Slide_P4_S3_Req1"): ("Grid Card TR", "Philosopher's Stone", "Unknotted Conduits (Razor-Straight Lines)", 0, 1.65, "Update Copy"),
    (16, "T_FF_Slide_P4_S3_Req2"): ("Grid Card BL", "Void Singularity", "Past Thunderheads (Storms Defeated)", 1, 0.25, "Update Copy + Retime to Seg 6 (+8.25s)"),
    (16, "T_FF_Slide_P4_S3_Req3"): ("Grid Card BR", "Reality Anchor", "Gleaming Blade (Aimed at Council Pride)", 1, 1.35, "Update Copy + Retime to Seg 6"),
    (16, "T_FF_Slide_GildedArrow"): ("Connecting Arrow", "(Shared Gilded Arrow)", "(Shared Gilded Arrow)", 1, 0.00, "Retime to Seg 6 (+8.25s)"),
    (16, "T_FF_Slide_P4_S3_Blueprint"): ("Right Blueprint Box", "plate_spire_p5_ascension.png (PHASE V: FINAL ASCENSION)", "Spire-Blade Piercing Storm Clouds (NB3 Plate)", 1, 0.45, "New NB3 Storm-Blade Plate + Retime"),
    (16, "T_FF_Slide_P4_S3_Plaque"): ("Bottom Plaque", "ALL WILL BE WELL — PROVIDED YOU TEND YOUR DUTY", "A GLEAMING BLADE AIMED AT THE COUNCIL'S PRIDE", 1, 2.50, "CRITICAL: Remove Old ADA Plaque"),

    # Slide 17 (Phase 4 S4 - Seg 7 @ +0.00s, Seg 8 @ +7.24s)
    (17, "T_FF_Slide_P4_S4_Header"): ("Header Banner", "MASTER ALDRIC'S COUNSEL / PRECEPTS BEFORE FINAL RITE", "ONE PHASE FROM LEGEND / COMMEMORATIVE MONUMENT", 0, 0.00, "CRITICAL: Rewrite Header + Retime"),
    (17, "T_FF_Slide_P4_S4_Card0"): ("Row Card 0", "HOLD STEADY! — Keep tribute lines flowing", "FURNACES HOTTER — Keep heads low through Phase IV!", 0, 0.35, "CRITICAL: Replace Card 0 Copy"),
    (17, "T_FF_Slide_P4_S4_Card1"): ("Row Card 1", "DRAFT WITH FORESIGHT! — Lay out Phase V workshops", "ONE SUPREME PHASE — Separates Aldric from absolute legend.", 0, 2.25, "CRITICAL: Replace Card 1 Copy"),
    (17, "T_FF_Slide_P4_S4_Card2"): ("Row Card 2", "THE ELEVENTH HOUR — Never scramble at Magnum Opus", "MARBLE STATUE DECREE — Commissioning a grand monument of Myself!", 1, 0.35, "CRITICAL: Replace Card 2 -> Marble Statue Art + Seg 8"),

    # Slide 18 (Phase 5 Splash - Seg 0 @ +0.00s)
    (18, "T_FF_Slide_P5_S0_TopBanner"): ("Top Banner", "THE ARCANE GUILD — FINAL PROCLAMATION", "THE ARCANE GUILD — FIFTH & FINAL TRIBUTE", 0, 0.00, "Rewrite + Retime"),
    (18, "T_FF_Slide_P5_S0_BotBanner"): ("Bottom Banner", "PHASE V • THE MAGNUM OPUS", "ASTRAL SIGIL LATTICES & GRAND GRIMOIRE NEXUSES", 0, 0.45, "Update to Exact Item Names"),
    (18, "T_FF_Slide_P5_S0_PhasePill"): ("Phase Pill", "REALMWARD SALVATION CHARTER", "PHASE V • FINAL ASCENSION", 0, 0.85, "CRITICAL PURGE: Remove Salvation Charter"),
    (18, "T_FF_Slide_P5_S0_Ribbon"): ("Top Sub-Ribbon", "NEWLY GILDED ILLUMINATIONS", "CLIMBING TOWARD THE WAITING HEAVENS", 0, 3.20, "Rewrite Ribbon + Retime"),

    # Slide 19 (Phase 5 S1 - Seg 1 @ +0.00s, Seg 2 @ +6.37s)
    (19, "T_FF_Slide_P5_S1_Header"): ("Header Banner", "TIME TO MARVEL / FINAL OFFERING TO SPIRE", "FORTY WINTERS IN THE MAKING / GLORIOUS VENGEANCE", 0, 0.00, "Rewrite Header + Retime"),
    (19, "T_FF_Slide_P5_S1_Card0"): ("Left Feature Card", "THE GRANDEST DEED / Pinnacle of all you wrought", "SELF-STIRRING CAULDRONS — Forty Winters Since Vaelen Mocked Me", 0, 0.35, "CRITICAL: Replace Art/Copy -> Dissertation Grudge"),
    (19, "T_FF_Slide_P5_S1_Card1"): ("Right Feature Card", "ONE HEARTBEAT / Marvel at how far you journeyed", "EVERY FURNACE & CONDUIT — Forged Across Elderglen for Payback", 1, 0.35, "CRITICAL: Replace Art/Copy -> Seg 2 (+6.37s)"),
    (19, "T_FF_Slide_P5_S1_Stamp"): ("Wax Stamp Slam", "SPLENDID — THAT IS PLENTY.", "AT LAST: SWEETEST VENGEANCE!", 1, 3.20, "CRITICAL: Replace Old Stamp + Retime"),

    # Slide 20 (Phase 5 S2 - Seg 3 @ +0.00s, Seg 4 @ +7.82s, Seg 5 @ +13.20s)
    (20, "T_FF_Slide_P5_S2_Header"): ("Header Banner", "THE CHARTER CONCLUDES / REALM SHALL SOON BE SAVED!", "VICTORY PREPARATIONS / SPELLING GREATNESS WITH AN 'A'", 0, 0.00, "CRITICAL PURGE: Remove 'Realm Saved' + Retime"),
    (20, "T_FF_Slide_P5_S2_Card0"): ("Left Feature Card", "AUTOMATED TRANSMUTATION / Do NOT meddle", "ROBES, CRYSTAL FLUTE & 16-PAGE SPEECH — My Triumph Prepared", 0, 0.35, "CRITICAL: Replace Art/Copy -> 16-Page Speech"),
    (20, "T_FF_Slide_P5_S2_Card1"): ("Right Feature Card", "THROW THE LEVER! / Counsel when stars align", "APPENDIX F FOOTNOTE — Your Brisk Dirt-Hauling Credit", 1, 0.35, "CRITICAL: Replace Art/Copy -> Shovel Footnote + Seg 4"),
    (20, "T_FF_Slide_P5_S2_Plaque"): ("Bottom Plaque", "REALMWARD SALVATION CHARTER — COMPLETE", "HISTORY BEGINS SPELLING GREATNESS WITH AN 'A'!", 2, 0.45, "CRITICAL PURGE: Remove Salvation Charter + Seg 5"),
}


INTRO_SECTIONS: list[tuple[str, float, float, list[int], str, str, str, str]] = [
    (
        "Intro 01: Obsidian Scrying Mirror + Rune Boot",
        0.00, 16.50, [0, 1, 2],
        "Black mirror -> gold pulsing filigree -> terminal 'ApprenticeMandate_Scroll_VIII.rune...100% / Grimoire Unsealed.' (audio starts 6.00s)",
        "OK — Already synced cleanly (no change required).",
        "(Optional NB3 upgrade only if replacing code-drawn boot screen)",
        "FantisFactory/Movies/IntroFrames/frame_0000..0395.jpg",
    ),
    (
        "Intro 02: Parchment Fade-In + Title Splash",
        16.50, 26.80, [4, 5],
        "Dark fade -> aged vellum -> Plate 01 Guild Crest + banners 'THE ARCANE GUILD / GRAND SPIRE COMMISSION'",
        "OK — Already synced cleanly (`Seg 4` starts 19.00s, `Seg 5` starts 26.00s).",
        "(Keep existing plate_01_crest.png — already matches Arrogant Archmage Aldric lore)",
        "assets/video/intro_plates/plate_01_crest.png",
    ),
    (
        "Intro 03: Three Sacred Vows Preamble",
        26.80, 32.00, [6],
        "Parchment table + compass rings + text 'THREE SACRED VOWS OF THE APPRENTICE: Craft • Automate • Explore the Wilds'",
        "OK — Matches Seg 6 ('precisely three sacred duties') at 30.00s.",
        "(Keep existing procedural parchment preamble)",
        "tools/video/build_intro_video.py",
    ),
    (
        "Intro 04: Vow I — CRAFT",
        32.00, 39.00, [7],
        "plate_02_craft.png + plaque 'VOW I: CRAFT — Erect Keep & Forge by Guild Law'",
        "OK — Matches Seg 7 (33.50s..40.52s) about Vaelen choking on sour wine over Keep & workshops.",
        "(Optional: already cohesive medieval forge illustration)",
        "assets/video/intro_plates/plate_02_craft.png",
    ),
    (
        "Intro 05: Vow II — AUTOMATE",
        39.00, 46.80, [8],
        "plate_03_automate.png + plaque 'VOW II: AUTOMATE — Master Belts, Boilers & Arcane Flow'",
        "OK — Matches Seg 8 (41.00s..48.69s) about automating every forge & roller belt.",
        "(Optional: already cohesive belt & boiler network illustration)",
        "assets/video/intro_plates/plate_03_automate.png",
    ),
    (
        "Intro 06: Vow III — EXPLORE THE WILDS + Tear Glitch",
        46.80, 59.35, [10, 11],
        "plate_04_explore.png + plaque 'VOW III: EXPLORE THE WILDS — Gather Ore & Ancient Relics' + glitch tears at 58.90s",
        "OK — Matches Seg 10-11 (50.50s..59.38s).",
        "(Keep existing plate_04_explore.png)",
        "assets/video/intro_plates/plate_04_explore.png",
    ),
    (
        "Intro 07: Somersloop Alien Interruption",
        59.35, 61.35, [12],
        "plate_05_somersloop_glitch.png + pulsing purple 'H E A R   O U R   S O N G'",
        "OK — Locked to Alien audio beat at 59.50s.",
        "(Keep existing Alien glitch — Aliens are preserved verbatim)",
        "assets/video/intro_plates/plate_05_somersloop_glitch.png",
    ),
    (
        "Intro 08: Closing Guild Crest Plaque",
        61.35, 65.93, [13, 14],
        "plate_01_crest.png + banners 'ORDER OF THE ARCANE SPIRE / MASTER ALDRIC THANKS YOU FOR YOUR DILIGENCE.'",
        "OPTIONAL POLISH: Line at build_intro_video.py:819 says 'MASTER ALDRIC THANKS YOU FOR YOUR DILIGENCE' while Seg 14 now says 'My motto: toil ceaselessly, glorify Aldric.' Swap plaque text + rebuild 1,582 JPG frames if desired.",
        "(Only text banner tweak in build_intro_video.py — no new Nano Banana 3 art needed)",
        "FantisFactory/Movies/IntroFrames/frame_1472..1581.jpg",
    ),
    (
        "Intro 09: Live Pod Descent in Engine",
        65.93, 162.07, list(range(16, 40)),
        "Video ends smoothly -> live UE5 cockpit landing sequence + timed VO cues (`Seg 16`–`39`)",
        "OK — Verified max 1.134x atempo, zero overflows after tightening Seg 14/27/29/32/33.",
        "(Engine 3D viewport — no video frames or NB3 plates used)",
        "VO_MSG_IntroSequence.uasset",
    ),
]


FICSMAS_SLIDES: list[tuple[str, list[int], str, str]] = [
    (
        "FICSMASSlide_1_C", [0],
        "Vanilla FICSMASSlide_1 (FICSIT holiday screen) while Aldric mocks the 'gilded Solstice Advent Calendar squatting like an overdressed toad'.",
        f"{STYLE_ANCHOR_PREFIX} Comedic medieval Winter Solstice parchment illustration: an absurdly oversized oak-and-gold Solstice Advent Calendar cabinet covered in 25 tiny numbered brass shutters squatting heavily in the middle of a humble stone apprentice cottage, looking ridiculously pompous like a jeweled toad. Leave top 14% and bottom 14% calm parchment for UI headers/subtitles. No text.",
    ),
    (
        "FICSMASSlide_2_C", [1, 2],
        "Vanilla FICSMASSlide_2 while Aldric complains about High Conclave tradition, Vaelen offering cold gruel, and Morwenna wanting damp kindling.",
        f"{STYLE_ANCHOR_PREFIX} Split comic parchment vignette: on the left, tight-fisted Archmage Vaelen grimacing while ladling thin grey cold gruel from a pewter bowl; on the right, haughty Lady Morwenna smugly offering a damp, moldy bundle of wet twigs tied with dull string. Festive pine needles and crimson wax seal borders, leaving clean top/bottom parchment margins. No text.",
    ),
    (
        "FICSMASSlide_3_C", [3, 4],
        "Vanilla FICSMASSlide_3 while Aldric brags about overriding them 'at staggering personal expense' and warns you to pray none of his tax bills fall out.",
        f"{STYLE_ANCHOR_PREFIX} Illuminated Winter Solstice treasury illustration: a heavy crimson-velvet money purse spilling a few glittery arcane baubles, candy canes wrapped in gold leaf, and a suspiciously folded parchment tax scroll sealed with an angry red Guild wax stamp tumbling out of an open carved oak calendar cubbyhole. Warm candlelight, clean top/bottom parchment borders. No text.",
    ),
    (
        "FICSMASSlide_4_C", [5, 6],
        "Vanilla FICSMASSlide_4 while Aldric tells you to bring Solstice Scrolls to Scholar's Study before frost dulls your wits, or lose your bedding in a Bog Iron pit.",
        f"{STYLE_ANCHOR_PREFIX} Wintry illuminated manuscript diptych: gleaming rolled frost-blue Solstice Scrolls tied with golden ribbon resting on a warm oak Scholar's Study lectern beside an inkwell, juxtaposed with a snowy cartoon-medieval warning medallion of an apprentice's abandoned wool blanket being hauled away beside a frosty Bog Iron pit. Leave top/bottom parchment clean. No text.",
    ),
    (
        "FICSMASSlide_5_C", [7, 8],
        "Vanilla FICSMASSlide_5 while Aldric orders you to wave upward with gratitude (in case Vaelen peeks) before his spiced cordial gets tepid.",
        f"{STYLE_ANCHOR_PREFIX} Medieval illuminated balcony vista: from high inside a warm candlelit sanctum window, a gilded goblet of steaming spiced crimson winter cordial sits on a brass tray while below in a snow-dusted valley courtyard a tiny hooded apprentice waves enthusiastically skyward at an open glowing Advent Calendar shutter. Clean top/bottom parchment margins. No text.",
    ),
]


def load_vo_by_asset() -> dict[str, dict[str, Any]]:
    """Load stitched VO timings and subtitles keyed by assetName."""
    data = json.loads(VO_MANIFEST_PATH.read_text(encoding="utf-8"))
    return {m["assetName"]: m for m in data.get("messages", [])}


def build_data_rows() -> tuple[list[list[Any]], list[list[Any]], list[list[Any]], list[list[Any]]]:
    """Generate all 4 spreadsheet tables cleanly from local ground-truth files."""
    slides, beats_by_slide, routes = parse_spire_inl(INL_PATH)
    vo_by_asset = load_vo_by_asset()

    # Map (asset_name, slide_id) -> list of subtitle indices assigned to this slide
    subs_by_slide: dict[int, list[int]] = {}
    old_start_by_slide: dict[int, float] = {}
    for rt in routes:
        sid = rt["slide_id"]
        subs_by_slide.setdefault(sid, []).append(rt["sub_idx"])
        old_start_by_slide[sid] = rt["old_slide_start_sec"]

    # Group slides per message asset to compute new start & end times
    slides_by_asset: dict[str, list[int]] = {}
    for s in slides:
        # Infer message asset from first route referencing slide_id
        matching_assets = {r["asset_name"] for r in routes if r["slide_id"] == s["slide_id"]}
        if len(matching_assets) != 1:
            raise RuntimeError(f"Slide {s['slide_id']} mapped to assets {matching_assets}")
        s["asset_name"] = next(iter(matching_assets))
        slides_by_asset.setdefault(s["asset_name"], []).append(s["slide_id"])

    # Compute exact Old Duration and New VO Start/End/Duration per slide
    new_timing_by_slide: dict[int, dict[str, Any]] = {}
    for asset_name, sids in slides_by_asset.items():
        vo_msg = vo_by_asset[asset_name]
        vo_subs = {int(x["index"]): x for x in vo_msg["subtitles"]}
        total_dur = float(vo_msg["totalDurationSec"])
        old_total = {
            "MSG_PA_Phase1_Loading": 45.97,
            "MSG_PA_Phase2_Loading": 48.84,
            "MSG_PA_Phase3_Loading": 59.54,
            "MSG_PA_Phase4_Loading": 49.29,
            "MSG_PA_Phase5_Loading": 32.53,
        }[asset_name]

        sids_sorted = sorted(sids, key=lambda sid: min(subs_by_slide[sid]))
        for pos, sid in enumerate(sids_sorted):
            seg_indices = sorted(subs_by_slide[sid])
            new_start = float(vo_subs[seg_indices[0]]["timeStamp"])
            old_start = old_start_by_slide[sid]
            if pos + 1 < len(sids_sorted):
                next_sid = sids_sorted[pos + 1]
                next_first_idx = min(subs_by_slide[next_sid])
                new_end = float(vo_subs[next_first_idx]["timeStamp"])
                old_end = old_start_by_slide[next_sid]
            else:
                new_end = total_dur
                old_end = old_total

            old_dur = max(0.0, old_end - old_start)
            new_dur = max(0.0, new_end - new_start)

            vo_lines_rel: list[str] = []
            seg_rel_starts: list[float] = []
            for seg_i in seg_indices:
                sub = vo_subs[seg_i]
                rel_t = float(sub["timeStamp"]) - new_start
                seg_rel_starts.append(rel_t)
                vo_lines_rel.append(
                    f"[+{rel_t:.2f}s | Seg {seg_i}] {sub['text']} ({sub['durationSec']:.2f}s)"
                )

            new_timing_by_slide[sid] = {
                "asset_name": asset_name,
                "seg_indices": seg_indices,
                "seg_rel_starts": seg_rel_starts,
                "old_start": old_start,
                "old_dur": old_dur,
                "new_start": new_start,
                "new_end": new_end,
                "new_dur": new_dur,
                "delta_start": new_start - old_start,
                "delta_dur": new_dur - old_dur,
                "vo_text_block": "\n".join(vo_lines_rel),
            }

    # --- TAB 1: Spire_Slides_21 ---
    tab1: list[list[Any]] = [[
        "Phase",
        "Slide ID",
        "Class Name",
        "Message Asset",
        "Subtitle Segs",
        "Old Start → Dur (s)",
        "New VO Start → End (s)",
        "New Slide Dur (s)",
        "Timing Shift (Δ Start / Δ Dur)",
        "New Arrogant Archmage VO Lines (Slide-Relative Timestamps)",
        "Current Slide Copy & Elements",
        "Priority / Work Needed",
        "Exact Changes Needed (Text, Timing, Code)",
        "Nano Banana 3 Art Direction & Prompt (Copy-Paste Ready)",
        "Target Output Filename & Spec",
        "Production Status",
    ]]

    for s in slides:
        sid = s["slide_id"]
        meta = SLIDE_PLANS[sid]
        tm = new_timing_by_slide[sid]
        seg_str = ", ".join(str(x) for x in tm["seg_indices"])
        tab1.append([
            meta["phase"],
            sid,
            s["class_name"],
            tm["asset_name"],
            f"Segs {seg_str}",
            f"{tm['old_start']:.2f}s (dur {tm['old_dur']:.2f}s)",
            f"{tm['new_start']:.2f}s → {tm['new_end']:.2f}s",
            round(tm["new_dur"], 2),
            f"{tm['delta_start']:+.2f}s start / {tm['delta_dur']:+.2f}s dur",
            tm["vo_text_block"],
            meta["current_copy"],
            meta["priority"],
            meta["changes"],
            meta["nano_prompt"],
            meta["target_file"],
            "Not Started",
        ])

    # --- TAB 2: Animation_Beats_Timing ---
    tab2: list[list[Any]] = [[
        "Phase",
        "Slide ID",
        "Slide Class",
        "Beat Slot / Texture Name",
        "Anim Style",
        "Canvas Rect (X, Y, W×H)",
        "Old Beat Start (s)",
        "Recommended New Beat Start (s)",
        "Old Baked Copy / Visual",
        "Recommended New Copy / Visual (Arrogant Archmage)",
        "Action Required",
    ]]

    seen_beats = 0
    for s in slides:
        sid = s["slide_id"]
        phase = SLIDE_PLANS[sid]["phase"]
        tm = new_timing_by_slide[sid]
        seg_rel = tm["seg_rel_starts"]
        max_safe_beat = max(0.25, tm["new_dur"] - 0.65)
        for b in beats_by_slide.get(sid, []):
            key = (sid, b["tex_name"])
            if key not in BEAT_UPDATES:
                raise KeyError(f"Unmapped beat spec: {key}")
            slot_label, old_copy, new_copy, rel_sub_pos, offset_after_sub, action = BEAT_UPDATES[key]
            base_rel = seg_rel[min(rel_sub_pos, len(seg_rel) - 1)]
            rec_start = round(min(max_safe_beat, max(0.0, base_rel + offset_after_sub)), 2)
            tab2.append([
                phase,
                sid,
                s["class_name"],
                f"{slot_label} ({b['tex_name']})",
                f"{b['anim_style']} ({b['anim_dur_sec']:.2f}s)",
                f"x={b['x']}, y={b['y']}, {b['w']}×{b['h']}",
                round(b["old_start_sec"], 2),
                rec_start,
                old_copy,
                new_copy,
                action,
            ])
            seen_beats += 1

    # --- TAB 3: Other_Presentations ---
    tab3: list[list[Any]] = [[
        "Presentation",
        "Segment / Slide",
        "Start → End (s)",
        "Duration (s)",
        "Sync Status",
        "New Arrogant Archmage VO Lines",
        "Current Visual / Banner",
        "Changes Needed",
        "Nano Banana 3 Art Prompt (Optional / Custom Override)",
        "Target Filename & Spec",
        "Production Status",
    ]]

    intro_msg = vo_by_asset["MSG_IntroSequence"]
    intro_subs = {int(x["index"]): x for x in intro_msg["subtitles"]}
    for label, st, en, seg_ids, cur_vis, status_txt, nb_prompt, target in INTRO_SECTIONS:
        vo_txt = "\n".join(
            f"[{intro_subs[i]['audioOffsetSec']:.2f}s | Seg {i}] {intro_subs[i]['text']}"
            for i in seg_ids
            if i in intro_subs and intro_subs[i]["text"].strip()
        )
        sync_flag = "OPTIONAL TEXT TWEAK" if "OPTIONAL" in status_txt else "SYNCED OK"
        tab3.append([
            "Drop Pod Intro (MSG_IntroSequence)",
            label,
            f"{st:.2f}s → {en:.2f}s",
            round(en - st, 2),
            sync_flag,
            vo_txt,
            cur_vis,
            status_txt,
            nb_prompt,
            target,
            "Done (Synced)" if sync_flag == "SYNCED OK" else "Optional Polish",
        ])

    ficsmas_msg = vo_by_asset["MSG_FICSMAS_Intro"]
    ficsmas_subs = {int(x["index"]): x for x in ficsmas_msg["subtitles"]}
    ficsmas_total = float(ficsmas_msg["totalDurationSec"])
    for idx_f, (slide_cls, seg_ids, cur_vis, nb_prompt) in enumerate(FICSMAS_SLIDES):
        st = float(ficsmas_subs[seg_ids[0]]["timeStamp"])
        if idx_f + 1 < len(FICSMAS_SLIDES):
            en = float(ficsmas_subs[FICSMAS_SLIDES[idx_f + 1][1][0]]["timeStamp"])
        else:
            en = ficsmas_total
        vo_txt = "\n".join(
            f"[{ficsmas_subs[i]['timeStamp']:.2f}s | Seg {i}] {ficsmas_subs[i]['text']}"
            for i in seg_ids
        )
        tab3.append([
            "Frosttide / FICSMAS (MSG_FICSMAS_Intro)",
            f"Slide {idx_f + 1}: {slide_cls}",
            f"{st:.2f}s → {en:.2f}s",
            round(en - st, 2),
            "TIMING OK (VANILLA SLIDE ART)",
            vo_txt,
            cur_vis,
            "Timing already synced via mSubtitles[].TimeStamp; optional if you want custom medieval Frosttide art replacing vanilla FICSIT FICSMAS slides.",
            nb_prompt,
            f"plate_frosttide_s{idx_f + 1}.png (1920x1080, Optional)",
            "Not Started",
        ])

    # --- TAB 4: Nano_Banana_3_Guide ---
    tab4: list[list[Any]] = [
        ["Section", "Topic", "Exact Specification / Copy-Paste Text", "Notes"],
        [
            "Style Bible",
            "Master Style Anchor Prefix (Locked in All Prompts)",
            STYLE_ANCHOR_PREFIX,
            "Paste or keep at the top of your Gemini / Nano Banana 3 conversation so all 21 slides share identical parchment warmth, ink weight, and brass lighting.",
        ],
        [
            "Style Bible",
            "FantisFactory Palette Hex Reference",
            "Parchment Light: #F6EBD0 | Warm Parchment Shadow: #E6CE98 | Walnut Ink: #26180E | Crimson Ink: #802216 | Ironwood Dark BG: #1E150F | Gold Trim: #E0B254 | Deep Gold: #805C22 | Wax Seal Red: #761818 | Cream Title Text: #F8E6B6",
            "Matches tools/video/build_intro_video.py and tools/video/build_spire_slides.py exact RGBA palette.",
        ],
        [
            "Nano Banana 3 Workflow",
            "Mode A (Recommended): Clean Textless Art Plates + Vector UI Typography",
            "Ask Nano Banana 3 for TEXTLESS 1920x1080 16:9 plates (no rendered words!) with quiet top 14% and bottom 14% margins. Save PNGs into assets/video/spire_plates/ (or a new folder). Antigravity then composites crisp Georgia Serif headers, banners, wax stamps, and animated card frames on top and updates GSubtitleRoutes[] + GSlideBeats_*[] timings automatically.",
            "Eliminates AI spelling typos and preserves individual Slate slide-in / StampSlam entrance animations synced to exact VO words.",
        ],
        [
            "Nano Banana 3 Workflow",
            "Mode B (Alternative): Full Pre-Rendered Hero Slides",
            "If you prefer Nano Banana 3 to generate the entire finished slide image with all visual elements together (still recommending clean/no small text, or carefully checked banners), export 1920x1080 PNG (16:9) named after Tab 1 Col O (Target Output Filename) and we can display them full-bleed inside UFFPresentationSlideWidget with clean top/bottom plaque overlays + synced VO timing.",
            "Faster in Gemini, fewer moving Slate layers, though hero illustration replaces individual popped cards inside the frame.",
        ],
        [
            "Layout & Safe Zones",
            "Virtual 16:9 Canvas & Overlay Safe Areas (1280×720 virtual / 1920×1080 1.5x)",
            "• Top 0%–14% (y = 0..100 / 150px @ 1080p): Header & Sub-banner plaques\n• Bottom 86%–100% (y = 600..720 / 900..1080px): Bottom narrative plaques + Satisfactory subtitle bar\n• Bottom-left circle (x=34..148, y=576..690 @ 720p): Wax Guild Seal overlay (keep empty if bShowGuildSeal=true)\n• Center / 14%–84% vertical band: Main hero art, vignettes, blueprint panels",
            "Important: Satisfactory renders closed-caption subtitles along the bottom center of the screen!",
        ],
        [
            "Priority Triage",
            "What MUST Change vs Optional Art Upgrades",
            "• ALL 21 SLIDES (0..20): Must update timings in FantisSpireSlidesManifestGenerated.inl (`GSubtitleRoutes` + `GSlideBeats_*`).\n• CRITICAL LORE/TEXT PURGE (10 slides): Slide 10 (Badger stamp), Slide 11 (Chronicles lead-in), Slide 12 (Salvation/Humankind), Slide 13 (Blackout Jest), Slide 15 (Secrecy quotes), Slide 16 (All Will Be Well plaque), Slide 17 (Old Counsel cards), Slide 18 (Realmward Salvation Charter), Slide 19 (One Heartbeat / Plenty stamp), Slide 20 (Realm Saved / Salvation Charter Complete).\n• TOPIC-SHIFT REWORK (7 slides): Slides 1, 2, 3, 5, 6, 7, 9, 14.\n• RETIME ONLY + OPTIONAL ART (3 splash slides): Slides 0, 4, 8.",
            "If you generate new Nano Banana 3 plates first for Critical/Topic-Shift slides (10–20, plus 1–3, 5–7, 9), we get huge visual + narrative parity across every phase.",
        ],
        [
            "Re-Integration",
            "Step-by-Step Once Your PNGs Are Ready",
            "1. Drop generated PNGs into `assets/video/spire_plates/` (or hand me a folder/Drive link).\n2. Tell me whether you chose Mode A (textless scene art + Python banners/stamps) or Mode B (full-bleed plates).\n3. I update `tools/video/build_spire_slides.py` to pull exact timings from `ada_vo_manifest.json` + regenerate `ue_layers/*.png` & `FantisSpireSlidesManifestGenerated.inl`.\n4. Run headless UE5 texture import (`ue_import_manifest_spire_slides.json`), run `test_spire_slides_linux.py` visual QA contact sheets, run `build_editor.sh` + `package_release.sh` + `deploy_local.sh`.",
            "Zero changes needed in `FantisNarrativePatcher.cpp` — it reads `FantisSpireSlidesManifestGenerated.inl` directly!",
        ],
    ]

    print(f"Prepared 4 tabs: Tab1={len(tab1)-1} slides, Tab2={seen_beats} beats, Tab3={len(tab3)-1} other rows, Tab4={len(tab4)-1} guide rows.")
    return tab1, tab2, tab3, tab4


def make_chunked_ops(tab_name: str, rows: list[list[Any]], chunk_size: int = 100) -> list[dict[str, Any]]:
    """Convert a 2D row table into gsheets mutate batch operations."""
    ops: list[dict[str, Any]] = []
    num_cols = len(rows[0])
    end_col = chr(ord("A") + num_cols - 1)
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


def emit_format_payloads(
    sheet_ids: list[int],
    row_counts: list[int],
    col_counts: list[int],
) -> None:
    """Emit Google Sheets raw-batch resize + styling + data-validation requests."""
    if len(sheet_ids) != 4:
        raise ValueError("Expected exactly 4 sheet IDs")

    header_bg = hex_to_rgb("#1B2A4A")
    header_fg = hex_to_rgb("#F8E6B6")
    zebra_bg = hex_to_rgb("#F9FAFC")
    prompt_tint = hex_to_rgb("#F3F0FF")
    vo_tint = hex_to_rgb("#F0F7F4")
    crit_bg = hex_to_rgb("#FADBD8")
    high_bg = hex_to_rgb("#FCF3CF")
    ok_bg = hex_to_rgb("#D5F5E3")

    col_widths_by_tab = [
        # Tab 1 (16 cols): Phase, Slide ID, Class Name, Asset, Subs, Old, New Start-End, New Dur, Shift, VO Lines, Current, Priority, Changes, NB3 Prompt, Target File, Status
        [85, 68, 220, 175, 115, 130, 135, 100, 145, 410, 320, 185, 420, 520, 230, 145],
        # Tab 2 (11 cols): Phase, ID, Class, Slot/Tex, Anim, Rect, Old Start, New Start, Old Copy, New Copy, Action
        [85, 68, 215, 250, 145, 160, 100, 125, 300, 320, 215],
        # Tab 3 (11 cols): Pres, Seg/Slide, Start-End, Dur, Sync, VO Lines, Visual, Changes, NB3 Prompt, Target, Status
        [205, 220, 125, 85, 165, 380, 300, 340, 460, 225, 135],
        # Tab 4 (4 cols): Section, Topic, Spec/Text, Notes
        [170, 250, 620, 420],
    ]
    frozen_cols_by_tab = [3, 4, 2, 2]

    reqs: list[dict[str, Any]] = []
    for idx, (sid, nrows, ncols) in enumerate(zip(sheet_ids, row_counts, col_counts)):
        reqs.append({
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sid,
                    "gridProperties": {
                        "rowCount": max(nrows + 15, 30),
                        "columnCount": ncols,
                        "frozenRowCount": 1,
                        "frozenColumnCount": frozen_cols_by_tab[idx],
                    },
                },
                "fields": "gridProperties(rowCount,columnCount,frozenRowCount,frozenColumnCount)",
            }
        })
        reqs.append({
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": ncols},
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
        })
        reqs.append({
            "repeatCell": {
                "range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": nrows, "startColumnIndex": 0, "endColumnIndex": ncols},
                "cell": {
                    "userEnteredFormat": {
                        "verticalAlignment": "TOP",
                        "wrapStrategy": "WRAP",
                        "textFormat": {"fontSize": 10},
                    }
                },
                "fields": "userEnteredFormat(verticalAlignment,wrapStrategy,textFormat.fontSize)",
            }
        })
        for r in range(2, nrows, 2):
            reqs.append({
                "repeatCell": {
                    "range": {"sheetId": sid, "startRowIndex": r, "endRowIndex": r + 1, "startColumnIndex": 0, "endColumnIndex": ncols},
                    "cell": {"userEnteredFormat": {"backgroundColor": zebra_bg}},
                    "fields": "userEnteredFormat.backgroundColor",
                }
            })
        for c_idx, px in enumerate(col_widths_by_tab[idx]):
            reqs.append({
                "updateDimensionProperties": {
                    "range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": c_idx, "endIndex": c_idx + 1},
                    "properties": {"pixelSize": px},
                    "fields": "pixelSize",
                }
            })
        if idx < 3:
            reqs.append({
                "setBasicFilter": {
                    "filter": {"range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": nrows, "startColumnIndex": 0, "endColumnIndex": ncols}}
                }
            })

    # Tab 1 highlights: Col J (VO lines), Col N (NB3 prompts), Priority conditional color, Status dropdown (Col P)
    reqs.append({
        "repeatCell": {
            "range": {"sheetId": sheet_ids[0], "startRowIndex": 1, "endRowIndex": row_counts[0], "startColumnIndex": 9, "endColumnIndex": 10},
            "cell": {"userEnteredFormat": {"backgroundColor": vo_tint}},
            "fields": "userEnteredFormat.backgroundColor",
        }
    })
    reqs.append({
        "repeatCell": {
            "range": {"sheetId": sheet_ids[0], "startRowIndex": 1, "endRowIndex": row_counts[0], "startColumnIndex": 13, "endColumnIndex": 14},
            "cell": {"userEnteredFormat": {"backgroundColor": prompt_tint}},
            "fields": "userEnteredFormat.backgroundColor",
        }
    })
    status_rule = {
        "condition": {
            "type": "ONE_OF_LIST",
            "values": [
                {"userEnteredValue": "Not Started"},
                {"userEnteredValue": "Prompting in Nano Banana 3"},
                {"userEnteredValue": "Art Ready"},
                {"userEnteredValue": "Wired in Code"},
                {"userEnteredValue": "Verified in UE5"},
                {"userEnteredValue": "Done (Synced)"},
                {"userEnteredValue": "Optional Polish"},
            ],
        },
        "showCustomUi": True,
        "strict": True,
    }
    reqs.append({
        "setDataValidation": {
            "range": {"sheetId": sheet_ids[0], "startRowIndex": 1, "endRowIndex": row_counts[0], "startColumnIndex": 15, "endColumnIndex": 16},
            "rule": status_rule,
        }
    })
    reqs.append({
        "setDataValidation": {
            "range": {"sheetId": sheet_ids[2], "startRowIndex": 1, "endRowIndex": row_counts[2], "startColumnIndex": 10, "endColumnIndex": 11},
            "rule": status_rule,
        }
    })

    # Conditional colors for Priority (Tab 1 Col L idx 11), Action (Tab 2 Col K idx 10), Sync Status (Tab 3 Col E idx 4)
    cond_ranges = [
        (sheet_ids[0], row_counts[0], 11, 12),
        (sheet_ids[1], row_counts[1], 10, 11),
        (sheet_ids[2], row_counts[2], 4, 5),
    ]
    for c_sid, c_rows, c0, c1 in cond_ranges:
        for substr, bg in (("CRITICAL", crit_bg), ("HIGH", high_bg), ("Rewrite", high_bg), ("Replace", high_bg), ("OK", ok_bg), ("Retime", ok_bg)):
            reqs.append({
                "addConditionalFormatRule": {
                    "rule": {
                        "ranges": [{"sheetId": c_sid, "startRowIndex": 1, "endRowIndex": c_rows, "startColumnIndex": c0, "endColumnIndex": c1}],
                        "booleanRule": {
                            "condition": {"type": "TEXT_CONTAINS", "values": [{"userEnteredValue": substr}]},
                            "format": {"backgroundColor": bg, "textFormat": {"bold": True}},
                        },
                    },
                    "index": 0,
                }
            })

    # Also shade Tab 3 Prompt Col I (idx 8)
    reqs.append({
        "repeatCell": {
            "range": {"sheetId": sheet_ids[2], "startRowIndex": 1, "endRowIndex": row_counts[2], "startColumnIndex": 8, "endColumnIndex": 9},
            "cell": {"userEnteredFormat": {"backgroundColor": prompt_tint}},
            "fields": "userEnteredFormat.backgroundColor",
        }
    })

    fmt_path = OUT_DIR / "format_raw.json"
    fmt_path.write_text(json.dumps({"requests": reqs}, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote format payload ({len(reqs)} requests) -> {fmt_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Spire Presentations Google Sheet payloads.")
    parser.add_argument(
        "--emit-format",
        nargs=4,
        type=int,
        metavar=("ID0", "ID1", "ID2", "ID3"),
        help="Emit format_raw.json for the 4 target sheetIds",
    )
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tab1, tab2, tab3, tab4 = build_data_rows()

    if args.emit_format:
        emit_format_payloads(
            list(args.emit_format),
            [len(tab1), len(tab2), len(tab3), len(tab4)],
            [len(tab1[0]), len(tab2[0]), len(tab3[0]), len(tab4[0])],
        )
        return 0

    tables = [
        ("Spire_Slides_21", "tab1_spire_slides_21.csv", "ops_tab1.json", tab1),
        ("Animation_Beats_Timing", "tab2_animation_beats_111.csv", "ops_tab2.json", tab2),
        ("Other_Presentations", "tab3_other_presentations.csv", "ops_tab3.json", tab3),
        ("Nano_Banana_3_Guide", "tab4_nano_banana_3_guide.csv", "ops_tab4.json", tab4),
    ]
    for tab_name, csv_name, ops_name, rows in tables:
        csv_path = OUT_DIR / csv_name
        with csv_path.open("w", encoding="utf-8", newline="") as fh:
            csv.writer(fh).writerows(rows)
        ops = make_chunked_ops(tab_name, rows, chunk_size=100)
        ops_path = OUT_DIR / ops_name
        ops_path.write_text(json.dumps(ops, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"  {tab_name}: {len(rows)-1} rows -> {csv_path.name}, {ops_path.name} ({len(ops)} ops)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
