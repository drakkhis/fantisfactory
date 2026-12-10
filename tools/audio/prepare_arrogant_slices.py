#!/usr/bin/env python3
"""Split all 628 active ADA/mixed messages into 16 de-anchored authoring slices for Arrogant Archmage Aldric."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CATALOG_PATH = REPO_ROOT / "docs" / "narrative" / "vanilla_ada_catalog.json"
IN_DIR = REPO_ROOT / "build" / "arrogant_slices" / "input"

CLASS_MAP: dict[str, str] = {
    "SpaceGiraffe": "Giant Bean-Strider (Tall Timber-Back)",
    "Hog": "Tusker Boar / Armored Razorhog",
    "AlphaHog": "Alpha Razorhog",
    "CliffHog": "Cliff-Crag Razorhog",
    "NuclearHog": "Blight-Fanged Razorhog",
    "Spitter": "Venom-Spitter Beast",
    "Stinger": "Cave-Spider / Void-Stinger",
    "CrabHatcher": "Mire-Mite Hatcher Pod",
    "FlyingCrab": "Winged Mire-Mite",
    "NonFlyingBird": "Flightless Vale-Fowl",
    "Desc_CircuitBoardHighSpeed": "High-Speed Rune Conduit (AI Limiter equivalent)",
    "Desc_Computer": "Chrono-Calculus Matrix (Computer equivalent)",
    "Desc_ComputerSuper": "Arch-Calculus Matrix (Supercomputer equivalent)",
    "Desc_DarkMatter": "Shadow-Essence Crystal",
    "Desc_Ficsonium": "Astral-Lead (Ficsonium)",
    "Desc_FicsoniumFuelRod": "Astral-Lead Resonance Rod",
    "Desc_Gift": "Frosttide Gift Parcel",
    "Desc_HardDrive": "Ancient Relic Slate (Hard Drive equivalent)",
    "Desc_HazmatFilter": "Aether-Ward Filter",
    "Desc_HighSpeedConnector": "Gilded Tri-Weaver Connector",
    "Desc_LiquidBiofuel": "Refined Sap-Oil Biofuel",
    "Desc_Medkit": "Alchemical Healing Draught",
    "Desc_Nobelisk": "Blasting Powder Charge",
    "Desc_NobeliskCluster": "Cluster Powder Charge",
    "Desc_NobeliskGas": "Noxious Fume Charge",
    "Desc_NobeliskNuke": "Sunfire Cataclysm Charge",
    "Desc_NuclearFuelRod": "Void-Shard Fuel Rod",
    "Desc_NuclearWaste": "Corrupted Blight-Ash (Nuclear Waste)",
    "Desc_PackagedWater": "Bottled Spring Water",
    "Desc_PlutoniumCell": "Deep-Blight Encased Cell",
    "Desc_PlutoniumFuelRod": "Deep-Blight Resonance Rod",
    "Desc_PlutoniumWaste": "Abyssal Blight-Ash (Plutonium Waste)",
    "Desc_QuantumCrystal": "Phase-Faceted Chrono Crystal (Time Crystal)",
    "Desc_SAM": "Raw Astral Ore (SAM)",
    "Desc_SAMIngot": "Refined Astral Ingot",
    "Desc_Snow": "Frosttide Snowball",
    "Desc_SuitJetpack": "Aether-Wing Flight Harness",
    "Desc_WAT1": "Somersloop Relic (Whispering Loop)",
    "Desc_WAT2": "Mercer Sphere Relic (Gazing Orb)",
    "Desc_XmasStar": "Solstice Guiding Star",
    "Desc_UraniumCell": "Encased Void-Shard Cell",
    "Desc_UraniumPellet": "Raw Void-Shard Pellet",
    "Desc_CrystalShard": "Resonance Shard (Power Shard)",
    "Desc_AlienPowerFuel": "Entropic Essence Cell (Alien Power Matrix)",
    "Desc_SingularityCell": "Singularity Core Vessel",
    "Desc_SpaceElevatorPart_1": "Spire Anchor Plating",
    "Desc_SpaceElevatorPart_2": "Arcane Gearwork Core",
    "Desc_SpaceElevatorPart_3": "Brass Conduit Lattice",
    "Desc_SpaceElevatorPart_4": "Star-Forged Control Seal",
    "Desc_SpaceElevatorPart_5": "Celestial Assembly Matrix",
    "Desc_SpaceElevatorPart_6": "Aether-Bound Steering Coil",
    "Desc_SpaceElevatorPart_7": "Astral Propulsion Vessel",
    "Desc_SpaceElevatorPart_8": "Harmonic Nuclear Relay",
    "Desc_SpaceElevatorPart_9": "Fused Dimensional Frame",
    "Desc_SpaceElevatorPart_10": "Quantum Pasta-Weave Coil",
    "Desc_SpaceElevatorPart_11": "Biochemical Star-Skein",
    "Desc_SpaceElevatorPart_12": "Ascension Crown Capstone",
    "BP_Weather_DoubleRainbow": "Double Rainbow Sky Phenomenon",
    "BP_Weather_Rain": "Rainstorm Weather Event",
}

TEXT_TO_FANTASY_REPLACEMENTS: list[tuple[str, str]] = [
    (r"\bPioneer\b", "Apprentice"),
    (r"\bPioneers\b", "Apprentices"),
    (r"\bFICSIT\b", "Arcane Guild"),
    (r"\bFICSMAS\b", "Frosttide"),
    (r"\bProject Assembly\b", "Spire of Ascension"),
    (r"\bSpace Elevator\b", "Spire of Ascension"),
    (r"\bDrop Pod\b", "Arrival Vessel"),
    (r"\bHUB\b", "Keep"),
    (r"\bMAM\b", "Scholar's Study"),
    (r"\bAWESOME Shop\b", "Guild Vault"),
    (r"\bAWESOME\b", "Guild"),
    (r"\bXeno-Zapper\b", "Warding Rod"),
    (r"\bXeno-Basher\b", "Thunder-Maul"),
    (r"\bChainsaw\b", "Woodcutter's Axe"),
    (r"\bBuild Gun\b", "Architect's Staff"),
    (r"\bHard Drive\b", "Ancient Relic Slate"),
    (r"\bData Cartridge\b", "Rune Tablet"),
    (r"\bCaterium\b", "Electrum / Caterium-Gold"),
    (r"\bBauxite\b", "Mithril-Red Bauxite"),
    (r"\bUranium\b", "Void-Shard Ore"),
    (r"\bPlutonium\b", "Deep-Blight"),
    (r"\bSAM\b", "Astral Ore"),
    (r"\bAI Limiter\b", "High-Speed Rune Conduit"),
    (r"\bSupercomputer\b", "Arch-Calculus Matrix"),
    (r"\bComputer\b", "Chrono-Calculus Matrix"),
    (r"\bSomersloop\b", "Whispering Loop Relic (Somersloop)"),
    (r"\bMercer Sphere\b", "Gazing Orb Relic (Mercer Sphere)"),
    (r"\bCoal-Powered Generator\b", "Firetube Steam Boiler & Brass Turbine"),
    (r"\bOil\b", "Crude Aether"),
    (r"\bFuel\b", "Aether Spirits"),
    (r"\bNuclear\b", "Void-Shard Arcane Power"),
    (r"\bHazmat Suit\b", "Blight-Ward Vestments"),
    (r"\bJetpack\b", "Aether-Wing Harness"),
    (r"\bHoverpack\b", "Levitation Mantle"),
    (r"\bHypertubes?\b", "Pneumatic Travel Tubes"),
    (r"\bPersonal Elevator\b", "Keep Lift / Sanctum Lift"),
    (r"\bBean\b", "Giant Bean-Strider"),
    (r"\bLizard Doggo\b", "Scaled Hound (Lizard Doggo)"),
]

INTRO_BEATS: dict[int, str] = {
    0: "Opening frame: Portal convoy detaches in upper atmosphere.",
    1: "Descent group #8 released toward frontier valley.",
    2: "Apprentice capsule stabilization before drop.",
    3: "Pause.",
    4: "Archmage introduces himself on the sending crystal.",
    5: "Introduction to his grand personal enterprise (building his Spire).",
    6: "Announcement that the Apprentice has 3 duties.",
    7: "Duty 1: Construct workshops and Keep buildings for him.",
    8: "Duty 2: Automate all labor so Aldric stays spotless.",
    9: "Pause.",
    10: "Duty 3: Explore and strip Elderglen of ores and relics.",
    11: "Warning about straying out of bounds, cut off abruptly...",
    12: "VERBATIM Alien Entity intrusion ('H E A R   O U R   S O N G'). Keep untouched.",
    13: "Archmage snaps back, pretending nothing interrupted him; boasts everyone expects results.",
    14: "Pompous Guild/Archmage motto closing the briefing.",
    15: "Pause.",
    16: "Entering sky/storm clouds.",
    17: "Pause.",
    18: "Countdown: 3...",
    19: "Countdown: 2...",
    20: "Countdown: 1...",
    21: "Initial air-braking spell engages.",
    22: "Pause.",
    23: "Wind turbulence within tolerable margin.",
    24: "Pause.",
    25: "Steep descent & rapid deceleration.",
    26: "Pause.",
    27: "Deploying silk braking canopy.",
    28: "Deploying reserve canopy.",
    29: "Canopy torn/abandoned mid-drop.",
    30: "Emergency landing thrusters / impact ward igniting.",
    31: "Pause.",
    32: "Heavy ground impact.",
    33: "Landing concluded.",
    34: "Arrival vessel status: dented/acceptable.",
    35: "Apprentice garb/ward status: intact.",
    36: "Apprentice bodily survival judged barely passable.",
    37: "Pause.",
    38: "Backhanded praise for surviving better than most prior recruits.",
    39: "Formal arrival proclamation in Elderglen valley.",
    40: "End marker (pause). Keep untouched.",
}

OUTRO_BEATS: dict[int, str] = {
    0: "Final ritual begins: initiating Spire of Ascension convergence.",
    1: "Binding heavy tribute vessels onto the Spire core.",
    2: "Pause.",
    3: "Aligning the vast celestial stone & brass rings.",
    4: "Pause.",
    5: "Securing the upper propulsion crown.",
    6: "Pause.",
    7: "Conduits & pressurized aether mains locked in.",
    8: "Pause.",
    9: "Seating the sanctum apex chamber.",
    10: "Pause.",
    11: "Sweeping final arcane wards across the Spire.",
    12: "All Spire conduits charged and singing.",
    13: "Releasing heavy outer scaffolding cages.",
    14: "Pause.",
    15: "Disengaging anchor clamps.",
    16: "Calculating astral trajectory to the High Conclave / heavens.",
    17: "Pause.",
    18: "Locking final tribute vault.",
    19: "Pause.",
    20: "Countdown start: 10...",
    21: "Countdown: 9...",
    22: "Countdown: 8...",
    23: "Countdown: 7...",
    24: "Countdown: 6...",
    25: "Countdown: 5...",
    26: "Countdown: 4...",
    27: "Countdown: 3, 2, 1 — Ascension / Ignition!",
    28: "End marker (pause). Keep untouched.",
}


def clean_class_token(raw: str) -> str:
    leaf = raw.split("/")[-1].split(".")[-1]
    if leaf.endswith("_C"):
        leaf = leaf[:-2]
    for prefix in ("Char_", "Build_", "Schematic_", "Research_", "SC_RSS_"):
        if leaf.startswith(prefix):
            pass
    for key, friendly in CLASS_MAP.items():
        if key in leaf:
            return friendly
    return leaf


def classify_sender(sub: dict[str, Any]) -> str:
    sc = (sub.get("senderClass") or "").lower()
    text = sub.get("subtitle") or ""
    if "alien" in sc or text.strip() == "H E A R   O U R   S O N G":
        return "alien"
    if not text.strip() or text == "SIGNALS END OF SUBTITLE. DO NOT REMOVE.":
        return "pause"
    return "master"


def to_fantasy_label(text: str) -> str:
    out = text
    for pat, repl in TEXT_TO_FANTASY_REPLACEMENTS:
        out = re.sub(pat, repl, out)
    return out


def format_conditions(conds: list[dict[str, Any]]) -> str:
    if not conds:
        return ""
    parts: list[str] = []
    for c in conds:
        dc = c.get("dependencyClass", "")
        if dc == "BP_GamePhaseReachedDependency_C":
            parts.append(f"Phase={c.get('mGamePhase', '')}")
        elif dc == "BP_SchematicPurchasedDependency_C":
            sch = [clean_class_token(x) for x in c.get("mSchematics", [])]
            parts.append(f"Requires unlocked: {', '.join(sch)}")
        elif dc == "BP_SchematicNotPurchasedDependency_C":
            sch = [clean_class_token(x) for x in c.get("mSchematics", [])]
            parts.append(f"Only if NOT unlocked yet: {', '.join(sch)}")
        elif dc == "BP_MessagePlayedDependency_C":
            ms = [clean_class_token(x) for x in c.get("mMessages", [])]
            parts.append(f"After {', '.join(ms)}")
        elif dc == "BP_MessageNotPlayedDependency_C":
            ms = [clean_class_token(x) for x in c.get("mMessages", [])]
            parts.append(f"Before {', '.join(ms)}")
        elif dc == "BP_RandomChanceDependency_C":
            pct = int(round(float(c.get("mRandomChance", 0.0)) * 100))
            parts.append(f"{pct}% chance")
    return "; ".join(parts)


def format_trigger_event(msg: dict[str, Any]) -> str:
    asset = msg["assetName"]
    cat = msg["category"]
    sub = msg.get("subCategory", "")
    title = " ".join((msg.get("title") or "").split())
    tc = msg.get("triggerClass") or ""
    ts = msg.get("triggerSummary") or {}
    cond_str = format_conditions(msg.get("conditions") or [])

    if asset == "MSG_IntroSequence":
        base = "Intro Cutscene — Drop Arrival & Descent into Valley"
    elif asset == "MSG_OutroSequence":
        base = "Outro Cutscene — Spire of Ascension Final Binding & Ignition"
    elif tc == "BP_SchematicPurchasedDependency_C":
        schs = [clean_class_token(x) for x in ts.get("mSchematics", [])]
        label = title or (", ".join(schs) if schs else asset)
        base = f"Unlocked Schematic: {label}" + (f" ({', '.join(schs)})" if schs else "")
    elif tc == "FGToiletFlushDependency":
        flushed = [clean_class_token(x) for x in ts.get("mFlushedItemClass", [])]
        label = title or asset
        base = f"Flushed Item in Quarters: {label}" + (f" [{', '.join(flushed[:3])}]" if flushed else "")
    elif tc == "BP_ItemPickedUpDependency_C":
        base = f"Collected Item ({sub or cat}): {title or asset}"
    elif tc == "FGTakeDamageDependency":
        actors = [clean_class_token(x) for x in ts.get("mActorClassContextFilter", [])]
        killing = ts.get("mOnlyKillingBlow", False)
        if sub == "Deaths":
            base = f"Apprentice Death & Respawn: {title or asset}"
        elif actors:
            act = ", ".join(actors)
            verb = "Killed" if killing else "Damaged/Encountered"
            base = f"Creature Combat ({verb} {act}): {title or asset}"
        else:
            base = f"Damage/Combat Trigger: {title or asset}"
    elif tc == "FGCalendarSlotUnlockedDependency":
        slot = ts.get("mSlot")
        day_str = f"Day {int(slot) + 1} " if slot is not None else ""
        items = [clean_class_token(x) for x in ts.get("mUnlockedItemClasses", [])]
        base = f"Frosttide Calendar {day_str}Opened: {title or asset}" + (f" ({', '.join(items)})" if items else "")
    elif tc == "FGPersonalElevatorDependency":
        sec = ts.get("mMinimumRequiredTravelTime")
        base = f"Sanctum/Personal Lift Ride ({sec}s+ travel): {title or asset}"
    elif tc == "BP_SchematicTypeDependency_C":
        scat = clean_class_token(ts.get("mSchematicCategory", ""))
        base = f"Guild Vault / Shop Purchase: {title or scat or asset}"
    elif tc == "BP_CurrentOnboardingStepDependency_C":
        step = clean_class_token(ts.get("mOnboardingStep", ""))
        base = f"Onboarding Step ({step}): {title or asset}"
    elif tc == "BP_SchematicSpammedDependency_C":
        cnt = ts.get("mRequiredPurchaseCount", "?")
        sec = ts.get("mTimeInterval", "?")
        base = f"Rapid Research Spam ({cnt} researches within {sec}s): {title or asset}"
    elif tc == "BP_ActorsBuiltDependency_C":
        base = f"First Constructed Building: {title or asset}"
    elif tc == "BP_GamePhaseReachedDependency_C":
        base = f"Spire Phase Reached ({ts.get('mGamePhase', '')}): {title or asset}"
    elif tc == "BP_LockSpaceElevatorShipmentDependency_C":
        base = f"Spire Shipment Sealed ({ts.get('mGamePhase', '')}): {title or asset}"
    elif tc == "BP_MessageInterruptedDependency_C":
        base = f"Priority Transmission Interrupted: {title or asset}"
    elif tc == "FGItemSinkDependency":
        items = [clean_class_token(x) for x in ts.get("mItemClasses", [])]
        base = f"Offered Item to Tribute Altar/Sink: {title or asset}" + (f" ({', '.join(items)})" if items else "")
    elif tc == "FGWeatherReactionSeenDependency":
        w = clean_class_token(ts.get("mWeatherReactionClass", ""))
        base = f"Weather Witnessed: {title or w or asset}"
    elif tc == "FGEventDisabledDependency":
        base = "Frosttide Seasonal Event Disabled by Player"
    elif tc == "FGCalendarOpenedDependency":
        base = "Frosttide Advent Calendar Opened First Time"
    elif tc == "BP_GameCompletedDependency_C":
        base = f"Spire Ascension Final Phase Completed: {title or asset}"
    elif tc == "BP_SpaceElevatorFullyBuiltDependency_C":
        base = f"Spire of Ascension First Constructed: {title or asset}"
    else:
        base = f"{cat}/{sub}: {title or asset}" if sub else f"{cat}: {title or asset}"

    if cond_str:
        base += f" [{cond_str}]"
    return base


def build_gameplay_hint(msg: dict[str, Any]) -> str:
    trig = format_trigger_event(msg)
    hint = to_fantasy_label(trig)
    if msg.get("subCategory") == "Emergency":
        hint += " — Player slammed the Lift emergency brake button."
    elif msg.get("assetName", "").startswith("MSG_Pelevator_Ride"):
        hint += " — Idle elevator music/banter while apprentice rides a vertical lift."
    elif msg.get("subCategory") == "FlushItem":
        hint += " — Apprentice tossed a prized guild/relic item down their quarters waste chute."
    elif msg.get("subCategory") == "OutOfBounds":
        hint += " — Apprentice wandered past the valley boundary wards into perilous voids/cliffs."
    elif msg.get("subCategory") == "Creatures":
        hint += " — Apprentice fought or slew local wildlife in Elderglen."
    elif msg.get("subCategory") == "Deaths":
        hint += " — Apprentice died and had to be painfully reconstituted back at the Keep."
    elif msg.get("subCategory") == "ProductionBuilding":
        hint += " — Apprentice erected a workshop/production edifice; Aldric reacts to their work."
    elif msg.get("subCategory") == "StructureBuilding":
        hint += " — Apprentice placed walls, foundations, pillars, or architectural masonry."
    return hint


def build_input_record(msg: dict[str, Any], wave_name: str) -> dict[str, Any]:
    asset = msg["assetName"]
    if asset in ("MSG_IntroSequence", "MSG_OutroSequence"):
        audio_mode = "fixed_timeline"
    elif msg["speakerClassification"] == "mixed_ada_alien":
        audio_mode = "mixed_alien_preserve"
    else:
        audio_mode = "custom_full"

    vsubs = msg.get("subtitles", [])
    subs_out: list[dict[str, Any]] = []
    for idx, s in enumerate(vsubs):
        sender = classify_sender(s)
        ts = float(s.get("timeStamp", 0.0))
        entry: dict[str, Any] = {
            "index": idx,
            "sender": sender,
        }
        if audio_mode == "fixed_timeline":
            entry["fixedTimeStamp"] = round(ts, 4)
            next_ts = float(vsubs[idx + 1].get("timeStamp", ts + 6.0)) if (idx + 1 < len(vsubs)) else ts + 6.0
            entry["slotBudgetSec"] = round(max(1.0, next_ts - ts), 3)
            beats = INTRO_BEATS if asset == "MSG_IntroSequence" else OUTRO_BEATS
            if idx in beats:
                entry["beatHint"] = beats[idx]
        if audio_mode == "mixed_alien_preserve":
            entry["vanillaTimeStamp"] = round(ts, 4)
        if sender != "master":
            entry["verbatimText"] = s.get("subtitle") or ""
        subs_out.append(entry)

    return {
        "assetName": asset,
        "wave": wave_name,
        "category": msg["category"],
        "subCategory": msg.get("subCategory", ""),
        "audioMode": audio_mode,
        "triggerEvent": format_trigger_event(msg),
        "gameplayHint": build_gameplay_hint(msg),
        "subtitles": subs_out,
    }


def split_evenly(items: list[dict[str, Any]], parts: int) -> list[list[dict[str, Any]]]:
    n = len(items)
    q, r = divmod(n, parts)
    out = []
    idx = 0
    for i in range(parts):
        sz = q + (1 if i < r else 0)
        out.append(items[idx : idx + sz])
        idx += sz
    return out


def main() -> int:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    # Map wave from existing scripts
    wave_by_asset: dict[str, str] = {}
    for p in sorted((REPO_ROOT / "docs" / "narrative" / "scripts").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        w = d.get("wave", p.stem)
        for m in d.get("messages", []):
            wave_by_asset[m["assetName"]] = w

    active = [
        m for m in catalog.get("messages", [])
        if not m.get("isLegacy", False) and m.get("speakerClassification") != "alien_only"
    ]

    slices: dict[str, list[dict[str, Any]]] = {
        "slice_01_intro_onboarding_t1": [],
        "slice_02_tiers_2_to_5": [],
        "slice_03_tiers_6_to_9": [],
        "slice_04_spire_outro_misc": [],
        "slice_05_mam_1": [],
        "slice_06_mam_2": [],
        "slice_07_mam_3": [],
        "slice_08_shop": [],
        "slice_09_pelevator": [],
        "slice_10_ficsmas": [],
        "slice_11_alien": [],
        "slice_12_actions_nonflush_1": [],
        "slice_13_actions_nonflush_2": [],
        "slice_14_flush_1": [],
        "slice_15_flush_2": [],
        "slice_16_flush_3": [],
    }

    pa_nonflush: list[dict[str, Any]] = []
    pa_flush: list[dict[str, Any]] = []

    for m in sorted(active, key=lambda x: (x["category"], x.get("subCategory", ""), x["assetName"])):
        cat = m["category"]
        sub = m.get("subCategory", "")
        if cat in ("IntroSequence", "Onboarding", "Tier1"):
            slices["slice_01_intro_onboarding_t1"].append(m)
        elif cat in ("Tier2", "Tier3", "Tier4", "Tier5"):
            slices["slice_02_tiers_2_to_5"].append(m)
        elif cat in ("Tier6", "Tier7", "Tier8", "Tier9"):
            slices["slice_03_tiers_6_to_9"].append(m)
        elif cat in ("ProjectAssembly", "OutroSequence", "Priority_Interruptions", "Weather"):
            slices["slice_04_spire_outro_misc"].append(m)
        elif cat == "MAM":
            if sub in ("AlienTech", "HardDrive", "Interruptions"):
                slices["slice_05_mam_1"].append(m)
            elif sub in ("Caterium", "Organisms", "Slugs"):
                slices["slice_06_mam_2"].append(m)
            else:
                slices["slice_07_mam_3"].append(m)
        elif cat == "Shop":
            slices["slice_08_shop"].append(m)
        elif cat == "PElevator":
            slices["slice_09_pelevator"].append(m)
        elif cat == "Ficsmas":
            slices["slice_10_ficsmas"].append(m)
        elif cat == "Alien":
            slices["slice_11_alien"].append(m)
        elif cat == "PlayerActions":
            if sub == "FlushItem":
                pa_flush.append(m)
            else:
                pa_nonflush.append(m)
        else:
            raise RuntimeError(f"Unhandled category: {cat} on {m['assetName']}")

    nf1, nf2 = split_evenly(pa_nonflush, 2)
    slices["slice_12_actions_nonflush_1"] = nf1
    slices["slice_13_actions_nonflush_2"] = nf2

    fl1, fl2, fl3 = split_evenly(pa_flush, 3)
    slices["slice_14_flush_1"] = fl1
    slices["slice_15_flush_2"] = fl2
    slices["slice_16_flush_3"] = fl3

    IN_DIR.mkdir(parents=True, exist_ok=True)
    total_msgs = 0
    total_subs = 0
    for sname, raw_msgs in slices.items():
        recs = [build_input_record(m, wave_by_asset[m["assetName"]]) for m in raw_msgs]
        sub_count = sum(len(r["subtitles"]) for r in recs)
        total_msgs += len(recs)
        total_subs += sub_count
        out_path = IN_DIR / f"{sname}.json"
        out_path.write_text(
            json.dumps({"slice": sname, "count": len(recs), "messages": recs}, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"  {sname}: {len(recs)} msgs, {sub_count} segments")

    assert total_msgs == 628, f"Expected 628 messages, got {total_msgs}"
    assert total_subs == 1505, f"Expected 1505 segments, got {total_subs}"
    print(f"Prepared 16 input slices: {total_msgs} messages, {total_subs} subtitle segments -> {IN_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
