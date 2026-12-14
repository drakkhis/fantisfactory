#!/usr/bin/env python3
"""Batch-generate and master FantisFactory machine, logistics, and handheld SFX
using local stabilityai/stable-audio-open-1.0 (stable-audio-sfx skill).

Run with the isolated stable-audio-sfx skill venv:
  ~/.gemini/config/skills/stable-audio-sfx/.venv/bin/python \
      tools/audio/generate_stable_audio_sfx.py --verify

Outputs 48 kHz, 16-bit signed PCM mono WAVs under assets/audio/sfx_mastered/
calibrated to Vanilla Satisfactory loudness levels:
  - Active machine loops:       -20.0 LUFS (10.0s seamless crossfaded loops)
  - Idle / ambient machine loops: -24.0 LUFS (10.0s seamless crossfaded loops)
  - Conveyor belt loops:        -27.0 LUFS (10.0s seamless crossfaded loops)
  - Handheld equipment loops:   -19.0 LUFS (8.5s seamless crossfaded loops)
  - Handheld / logistics one-shots: -15.0 LUFS (trimmed, peak <= -0.8 dBFS)
"""

from __future__ import annotations

import argparse
import dataclasses
import math
import os
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

DEFAULT_HF_CACHE = Path("/mnt/Workspace/AI/stable-audio-sfx/hf_cache/hub")
DEFAULT_XET_CACHE = Path("/mnt/Workspace/AI/stable-audio-sfx/hf_cache/xet")
if "HF_XET_CACHE" not in os.environ and DEFAULT_XET_CACHE.parent.parent.exists():
    DEFAULT_XET_CACHE.mkdir(parents=True, exist_ok=True)
    os.environ["HF_XET_CACHE"] = str(DEFAULT_XET_CACHE)

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
SFX_MASTERED_DIR = REPO_ROOT / "assets" / "audio" / "sfx_mastered"
SR = 48000
MODEL_ID = "stabilityai/stable-audio-open-1.0"
DEFAULT_NEG = "music, melody, vocals, speech, singing, low quality, distortion, clipping, background hiss, chatter"
DRY_NEG = DEFAULT_NEG + ", heavy reverb, distant echo"
NO_BELL_NEG = DEFAULT_NEG + ", bell, chime, gong, church bell, metallic ring"


@dataclasses.dataclass(frozen=True)
class SfxGenSpec:
    rel_out: str
    prompt: str
    duration: float
    target_lufs: float
    is_loop: bool
    seed: int
    negative: str = DEFAULT_NEG
    highpass_hz: float = 40.0
    lowpass_hz: float = 16000.0
    trim_silence: bool = True
    max_oneshot_dur: float = 0.0  # optional hard trim ceiling for snappy one-shots


# Comprehensive catalog covering EVERY FantisFactory machine (Tiers 0-9 + MAM),
# logistics belt/tube/pad, and EVERY handheld equipment item.
SFX_CATALOG: tuple[SfxGenSpec, ...] = (
    # =========================================================================
    # TIER 0-1: MEDIEVAL TIMBER, STONE & HEARTH MACHINES
    # =========================================================================
    SfxGenSpec(
        "Machines/SW_FF_Hearth_Burn_Loop.wav",
        "steady crackling oak wood hearth fire burning inside a thick stone fireplace chimney, warm low flames and gentle wood ember pops, constant continuous level, close studio field recording",
        10.0, -20.0, True, 1001,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Bloomery_Active_Loop.wav",
        "medieval stone blacksmith bloomery furnace roaring with rhythmic hand-pumped leather bellows blowing air into glowing charcoal coals, warm whooshing flames and steady forge draft, continuous steady loop",
        10.0, -20.0, True, 1002,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Bloomery_Idle_Loop.wav",
        "quiet glowing charcoal bed inside a stone bloomery furnace with soft ember crackle and gentle warm chimney draft, low steady ambient texture",
        10.0, -24.0, True, 1003,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Sawmill_Active_Loop.wav",
        "medieval guild wood-shaping mill workshop machine running steadily, heavy turning wooden flywheel, rhythmic mechanical timber stamping press thumping and crisp wood planing clatter, continuous loop",
        10.0, -20.0, True, 1004,
    ),
    SfxGenSpec(
        "Machines/SW_FF_TimberAuger_Active_Loop.wav",
        "heavy iron corkscrew earth auger boring down into solid stone and gravel inside a creaking oak timber derrick frame, rhythmic grinding crunch and wooden gear rumble, continuous loop",
        10.0, -20.0, True, 1005,
    ),
    SfxGenSpec(
        "Machines/SW_FF_HandDredge_Active_Loop.wav",
        "compact mechanical hand-cranked iron ore dredge ratcheting steadily, clicking iron gears and rhythmic metal scoop scraping gravel and small stones, close microphone continuous loop",
        10.0, -20.0, True, 1006,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Windmill_Timber_Loop.wav",
        "large wooden medieval windmill turning steadily in brisk wind, deep sweeping canvas sail air whoosh with gentle rhythmic oak axle wood creak, continuous loop",
        10.0, -24.0, True, 1007,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Windmill_Brake.wav",
        "heavy oak wooden windmill brake lever clamping onto a spinning wooden shaft, creaking timber friction groaning to a firm clunk stop, dry close recording",
        2.6, -15.0, False, 1008, DRY_NEG, max_oneshot_dur=2.4,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Study_Idle_Loop.wav",
        "quiet medieval scholar alchemist study desk ambience, soft steady ticking brass astrolabe clockwork, faint burning candle flutter and gentle parchment rustle, steady low loop",
        10.0, -24.0, True, 1009,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Study_Complete.wav",
        "single warm resonant antique brass handbell chime struck once with crisp wooden parchment scroll unfurling snap, clean short room decay, close studio foley",
        2.6, -15.0, False, 1010, max_oneshot_dur=2.4,
    ),

    # =========================================================================
    # TIER 2: MASONRY, GUILD KILN & EARLY LOGISTICS
    # =========================================================================
    SfxGenSpec(
        "Machines/SW_FF_Mason_Active_Loop.wav",
        "heavy medieval stone-and-iron mechanical screw press workshop running steadily, meshing cast iron spur gears, spinning flywheel whir and rhythmic heavy iron press ram stamping down, continuous loop",
        10.0, -20.0, True, 2001,
    ),
    SfxGenSpec(
        "Machines/SW_FF_GuildKiln_Active_Loop.wav",
        "large brick beehive industrial kiln furnace roaring steadily while crushing and burning tribute materials, deep stone oven fire rumble and occasional stone rubble crunch, continuous loop",
        10.0, -20.0, True, 2002,
    ),
    SfxGenSpec(
        "Machines/SW_FF_GuildKiln_Idle_Loop.wav",
        "steady quiet warm draft inside a brick beehive kiln hearth with soft distant embers crackling, low consistent ambient texture",
        10.0, -24.0, True, 2003,
    ),
    SfxGenSpec(
        "Logistics/SW_FF_Catapult_Launch.wav",
        "heavy wooden medieval torsion catapult spring arm snapping upward rapidly with tight hemp rope twang and brisk air whoosh, punchy close foley",
        1.8, -15.0, False, 2004, DRY_NEG, max_oneshot_dur=1.6,
    ),
    SfxGenSpec(
        "Logistics/SW_FF_Haystack_Land.wav",
        "person landing softly into a thick dry straw haystack cushion, muffled soft thump followed by crisp dry hay rustling, close microphone foley",
        1.6, -15.0, False, 2005, DRY_NEG, max_oneshot_dur=1.4,
    ),

    # =========================================================================
    # TIER 3-4: BRASS FOUNDRY, WATERWHEEL, STEAM & CLOCKWORK
    # =========================================================================
    SfxGenSpec(
        "Machines/SW_FF_Foundry_Active_Loop.wav",
        "large roaring brass smelting crucible foundry with twin heavy leather blast bellows pumping rhythmically, deep molten furnace roar and hot metallic hiss, continuous steady loop",
        10.0, -20.0, True, 3001,
    ),
    SfxGenSpec(
        "Machines/SW_FF_WaterWheel_Active_Loop.wav",
        "heavy wooden river waterwheel turning steadily through flowing stream water, rhythmic wet timber paddles splashing and steady wooden water pump chug, continuous loop",
        10.0, -20.0, True, 3002,
    ),
    SfxGenSpec(
        "Machines/SW_FF_ClockworkPump_Active_Loop.wav",
        "compact brass clockwork water pipeline pump running steadily, rhythmic reciprocating brass piston stroke, pressurized rushing water pulse and crisp mechanical gear tick, continuous loop",
        10.0, -20.0, True, 3003,
    ),
    SfxGenSpec(
        "Machines/SW_FF_SteamBoiler_Active_Loop.wav",
        "large pressurized riveted copper steam boiler running under full fire, deep furnace firebox rumble, heavy boiling water simmer and steady high-pressure steam valve hiss, continuous loop",
        10.0, -20.0, True, 3004,
    ),
    SfxGenSpec(
        "Machines/SW_FF_SteamBoiler_Idle_Loop.wav",
        "quiet simmering pressurized copper steam boiler at standby, gentle hot water bubbling inside metal tank with faint soft steam hiss, low steady ambient loop",
        10.0, -24.0, True, 3005,
    ),
    SfxGenSpec(
        "Machines/SW_FF_SteamTurbine_Active_Loop.wav",
        "heavy steampunk brass steam turbine generator spinning smoothly at high speed, warm resonant spinning flywheel hum and steady pressurized steam rushing through brass blades, continuous loop",
        10.0, -20.0, True, 3006,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Windmill_Masonry_Loop.wav",
        "tall stone masonry windmill turning powerfully in strong wind, deep heavy millstone grinding rumble inside stone tower and brisk sweeping sail air whooshes, continuous loop",
        10.0, -24.0, True, 3007,
    ),
    SfxGenSpec(
        "Machines/SW_FF_ClockworkAssembler_Active_Loop.wav",
        "intricate grand brass clockwork manufacturing engine running steadily, synchronized interlocking bronze gears, rhythmic cam levers clicking and solid mechanical press thumps, continuous loop",
        10.0, -20.0, True, 4001,
    ),
    SfxGenSpec(
        "Machines/SW_FF_DeepDrill_Active_Loop.wav",
        "heavy steampunk iron rotary percussion mining drill boring deep into bedrock, powerful steady pneumatic piston hammering, churning drill bit grind and steam puffing, continuous loop",
        10.0, -20.0, True, 4002,
    ),
    SfxGenSpec(
        "Machines/SW_FF_AetherCapacitor_Idle_Loop.wav",
        "arcane brass-and-glass power storage capacitor spinning gently, smooth steady low resonant electric crystal hum with soft glass harmonic shimmer, constant ambient loop",
        10.0, -24.0, True, 4003,
    ),
    SfxGenSpec(
        "Logistics/SW_FF_PneumaticTube_Loop.wav",
        "steady pressurized rushing air draft flowing through a sealed brass and glass pneumatic dispatch tube, smooth continuous wind suction hum",
        10.0, -20.0, True, 4004,
    ),
    SfxGenSpec(
        "Logistics/SW_FF_PneumaticIntake_Whoosh.wav",
        "sudden pressurized pneumatic brass dispatch tube vacuum suction whoosh pulling an object inside with a crisp pneumatic thump, close foley",
        1.8, -15.0, False, 4005, DRY_NEG, max_oneshot_dur=1.5,
    ),

    # =========================================================================
    # TIER 5-6: LEY-LINE PUMPJACK, ALEMBIC, BOTTLER, AETHER ENGINE, GEOTHERMAL, SPIRE
    # =========================================================================
    SfxGenSpec(
        "Machines/SW_FF_LeyExtractor_Active_Loop.wav",
        "heavy Victorian iron oil pumpjack walking beam rocking steadily up and down, rhythmic creaking steel rocker arm, turning cast-iron flywheels and deep wet subterranean suction pulse, continuous loop",
        10.0, -20.0, True, 5001,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Alembic_Active_Loop.wav",
        "large industrial alchemical copper distillation refinery running continuously, vigorously boiling liquid inside large glass retorts, steady bubbling condensers and pressurized brass pipe steam hiss, continuous loop",
        10.0, -20.0, True, 5002,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Alembic_Idle_Loop.wav",
        "quiet simmering alchemical copper distillation vessel with soft slow liquid bubbling and gentle warm flue draft, low steady ambient loop",
        10.0, -24.0, True, 5003,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Bottler_Active_Loop.wav",
        "steampunk mechanical glass bottle filling carousel machine operating steadily, rhythmic indexing brass turntable clicks, delicate glass phial clinking and crisp pressurized fluid siphon bursts, continuous loop",
        10.0, -20.0, True, 5004,
    ),
    SfxGenSpec(
        "Machines/SW_FF_AetherEngine_Active_Loop.wav",
        "massive four-cylinder steampunk aether combustion generator running steadily, deep rhythmic piston chugging, heavy spinning cast-iron side flywheels and warm pressurized exhaust throb, continuous loop",
        10.0, -20.0, True, 5005,
    ),
    SfxGenSpec(
        "Machines/SW_FF_GeothermalTap_Active_Loop.wav",
        "deep volcanic geothermal steam vent tapped by heavy brass pipes and spinning governor flywheels, rushing underground hot steam roar with undulating pressurized turbine hum, continuous loop",
        10.0, -20.0, True, 5006,
    ),
    SfxGenSpec(
        "Machines/SW_FF_ScryingSpire_Active_Loop.wav",
        "tall arcane brass observatory astrolabe tower rotating slowly in high wind with deep ethereal glass-bowl resonance and periodic subtle crystalline sonar pulse, steady atmospheric loop",
        10.0, -22.0, True, 6001,
    ),
    SfxGenSpec(
        "Machines/SW_FF_PowerAugmenter_Active_Loop.wav",
        "arcane crystalline power amplifier shrine humming steadily, deep resonant harmonic energy beam vibrating inside spinning brass gyroscope rings with gentle electrostatic crackle, continuous loop",
        10.0, -20.0, True, 6002,
    ),

    # =========================================================================
    # TIER 7-8: CALCINATOR, MANA REACTOR, ROOKERY, LEY-WELL, DEEP-BORE MK3, MONOLITH
    # =========================================================================
    SfxGenSpec(
        "Machines/SW_FF_Calcinator_Active_Loop.wav",
        "heavy alchemical rotary cauldron blender churning viscous bubbling liquid with brass agitator paddles inside a heated stone vat, rhythmic wet swirling splash and warm crucible hiss, continuous loop",
        10.0, -20.0, True, 7001,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Calcinator_Idle_Loop.wav",
        "quiet warm stone alchemical crucible vat simmering gently with slow soft liquid bubbles, low steady ambient loop",
        10.0, -24.0, True, 7002,
    ),
    SfxGenSpec(
        "Machines/SW_FF_ManaReactor_Active_Loop.wav",
        "colossal arcane mana containment reactor running at full output, deep powerful resonant crystalline core hum, steady pulsing electromagnetic containment vibration and crackling emerald energy arcs, continuous loop",
        10.0, -20.0, True, 8001,
    ),
    SfxGenSpec(
        "Machines/SW_FF_ManaReactor_Idle_Loop.wav",
        "deep quiet standby hum of a tall glass arcane crystal containment tower, warm low harmonic resonance, steady ambient loop",
        10.0, -24.0, True, 8002,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Rookery_Active_Loop.wav",
        "arcane clockwork owl courier landing tower active, gentle ticking brass homing beacon, soft mechanical clockwork whirring and faint resonant arcane landing-pad hum, continuous loop",
        10.0, -21.0, True, 8003,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Rookery_Idle_Loop.wav",
        "quiet stone belfry courier tower rooftop ambience with subtle ticking brass clockwork beacon and gentle breeze, low continuous loop",
        10.0, -24.0, True, 8004,
    ),
    SfxGenSpec(
        "Machines/SW_FF_LeyResonator_Active_Loop.wav",
        "giant heavy hydraulic seismic thumper hammer operating rhythmically every three seconds, pressurized hydraulic lift whine with electric crystal charge building up then slamming down into bedrock with deep resonant earth thud, continuous loop",
        10.0, -20.0, True, 8005,
    ),
    SfxGenSpec(
        "Machines/SW_FF_LeyWellTap_Active_Loop.wav",
        "pressurized arcane fluid siphon shrine drawing glowing liquid upward from bedrock through thick copper pipes, steady rushing fluid suction and resonant crystal hum, continuous loop",
        10.0, -20.0, True, 8006,
    ),
    SfxGenSpec(
        "Machines/SW_FF_DeepBoreMk3_Active_Loop.wav",
        "massive runic-augmented heavy bedrock mining drill boring relentlessly into deep earth, thunderous rotary stone grinding, mechanical percussion rumble and high-energy crystal resonance whine, continuous loop",
        10.0, -20.0, True, 8007,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Monolith_Active_Loop.wav",
        "high-voltage arcane particle accelerator torus roaring with surging plasma current, rising electromagnetic induction coil whine, intense crackling forked lightning arcs snapping around copper rings, continuous loop",
        10.0, -19.5, True, 8008,
    ),
    SfxGenSpec(
        "Machines/SW_FF_Monolith_Idle_Loop.wav",
        "charged arcane observatory coil tower on standby, low deep steady electromagnetic transformer hum with occasional tiny faint electrostatic spark tick, continuous loop",
        10.0, -24.0, True, 8009,
    ),

    # =========================================================================
    # TIER 9: CELESTIAL ALTAR, SINGULARITY FORGE & ASTRAL GATES
    # =========================================================================
    SfxGenSpec(
        "Machines/SW_FF_CelestialAltar_Active_Loop.wav",
        "grand rotating brass celestial astrolabe transmutation machine operating at full power, deep resonant harmonic crystal vibration, surging arcane energy arcs crackling and shimmering metallic overtones, continuous loop",
        10.0, -20.0, True, 9001,
    ),
    SfxGenSpec(
        "Machines/SW_FF_CelestialAltar_Idle_Loop.wav",
        "quiet hovering brass astrolabe altar on standby, soft warm harmonic glass-harp hum and gentle crystalline shimmer, steady low ambient loop",
        10.0, -24.0, True, 9002,
    ),
    SfxGenSpec(
        "Machines/SW_FF_SingularityForge_Active_Loop.wav",
        "cosmic arcane singularity forge running at peak energy, deep pulsating sub-bass gravity vortex rumble, swirling high-energy plasma rings spinning rapidly with crisp snapping starlight lightning discharges, continuous loop",
        10.0, -19.5, True, 9003,
    ),
    SfxGenSpec(
        "Machines/SW_FF_SingularityForge_Idle_Loop.wav",
        "quiet floating dark-matter crystal core suspended inside stone piers, deep gentle sub-bass hum and subtle shimmering cosmic resonance, continuous loop",
        10.0, -24.0, True, 9004,
    ),
    SfxGenSpec(
        "Machines/SW_FF_AstralGate_Active_Loop.wav",
        "open shimmering arcane dimensional stone portal archway active, ethereal swirling energy veil rush, deep warm spatial resonance hum and crystalline starlight shimmer, continuous loop",
        10.0, -20.0, True, 9005,
    ),
    SfxGenSpec(
        "Machines/SW_FF_AstralGate_Idle_Loop.wav",
        "dormant stone-and-gold astral portal archway hum, soft low crystalline stone resonance waiting to link, steady ambient loop",
        10.0, -24.0, True, 9006,
    ),

    # =========================================================================
    # LOGISTICS CONVEYOR BELTS (TIERS 0-9)
    # =========================================================================
    SfxGenSpec(
        "Logistics/SW_FF_Belt_WoodRollers_Loop.wav",
        "wooden roller conveyor track turning steadily, soft rhythmic hollow oak dowel rollers clattering gently on timber rails, quiet steady mechanical texture loop",
        10.0, -27.0, True, 9501,
    ),
    SfxGenSpec(
        "Logistics/SW_FF_Belt_IronRiveted_Loop.wav",
        "riveted iron slat conveyor belt running smoothly, quiet steady metallic link rattle and greased iron roller hum, continuous subtle mechanical loop",
        10.0, -27.0, True, 9502,
    ),
    SfxGenSpec(
        "Logistics/SW_FF_Belt_Clockwork_Loop.wav",
        "precision brass clockwork conveyor track moving briskly, smooth rhythmic bronze gear whirring and crisp light mechanical rollers, quiet steady loop",
        10.0, -27.0, True, 9503,
    ),
    SfxGenSpec(
        "Logistics/SW_FF_Belt_Arcane_Loop.wav",
        "high-speed arcane crystal levitation conveyor glide track, smooth silky harmonic air rush and delicate crystalline energy shimmer, quiet steady loop",
        10.0, -27.0, True, 9504,
    ),

    # =========================================================================
    # HANDHELD EQUIPMENT: WOODCUTTER'S AXE (NO SWING SFX!)
    # =========================================================================
    SfxGenSpec(
        "Equipment/SW_FF_Axe_Equip_01.wav",
        "wooden axe handle firmly grabbed with leather gloves and lifted from a leather belt loop, crisp solid oak wood tap and dry leather rustle, ultra dry close foley",
        1.2, -15.5, False, 11001, NO_BELL_NEG + ", sword unsheathe, metallic ring, reverb", max_oneshot_dur=0.75,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_Equip_02.wav",
        "heavy oak lumberjack axe haft gripped briskly in leather hands with subtle dull wood thud, ultra dry close studio foley",
        1.2, -15.5, False, 11002, NO_BELL_NEG + ", sword unsheathe, metallic ring, reverb", max_oneshot_dur=0.75,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_Unequip_01.wav",
        "wooden axe handle sliding securely back into a leather belt holster with a soft muffled wood-and-leather thump, dry close foley",
        1.2, -15.5, False, 11003, NO_BELL_NEG + ", reverb", max_oneshot_dur=0.75,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_ChopWood_01.wav",
        "sharp steel woodcutter axe blade biting deep into a solid oak tree trunk, punchy crisp wooden chop impact with flying wood chip crack, close dry outdoor foley",
        1.2, -15.0, False, 11004, DRY_NEG, max_oneshot_dur=0.85,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_ChopWood_02.wav",
        "heavy steel lumberjack axe striking hard into thick pine timber, solid resonant wood thunk and crisp splintering crack, close dry foley",
        1.2, -15.0, False, 11005, DRY_NEG, max_oneshot_dur=0.85,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_ChopWood_03.wav",
        "sharp hand axe chopping cleanly into seasoned hardwood log, crisp deep wooden thwack with sharp bark crack, dry close microphone foley",
        1.2, -15.0, False, 11006, DRY_NEG, max_oneshot_dur=0.85,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_ChopWood_04.wav",
        "forceful steel axe blow cleaving into dense oak trunk, deep woody thud and crisp splinter snap, close dry foley",
        1.2, -15.0, False, 11007, DRY_NEG, max_oneshot_dur=0.85,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_TreeFell_01.wav",
        "large forest tree trunk cracking loudly, splintering wood fibers groaning then crashing heavily down onto mossy ground with leafy branch rustle, outdoor field recording",
        3.2, -15.0, False, 11008, DEFAULT_NEG, max_oneshot_dur=3.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_TreeFell_02.wav",
        "tall timber tree snapping at the base with sharp wood cracks and falling to earth with a deep thud and rustling foliage, crisp outdoor recording",
        3.2, -15.0, False, 11009, DEFAULT_NEG, max_oneshot_dur=3.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_BrushClear_01.wav",
        "sharp blade slicing cleanly through dense green forest bushes and woody twigs, crisp twig snaps and leafy foliage slash, dry close foley",
        1.2, -15.0, False, 11010, DRY_NEG, max_oneshot_dur=0.9,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_BrushClear_02.wav",
        "quick crisp brushwood hack cutting through dry branches and thick leaves, sharp snap and leafy rustle, close microphone foley",
        1.2, -15.0, False, 11011, DRY_NEG, max_oneshot_dur=0.9,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Axe_HitStone_01.wav",
        "steel axe blade glancing sharply off a hard granite boulder, dull heavy metallic clink and stony chip spark, dry close foley",
        1.2, -15.0, False, 11012, DRY_NEG, max_oneshot_dur=0.9,
    ),

    # =========================================================================
    # HANDHELD EQUIPMENT: WARDING ROD & THUNDER MAUL (MELEE)
    # =========================================================================
    SfxGenSpec(
        "Equipment/SW_FF_WardingRod_Equip.wav",
        "ornate brass-and-oak arcane warding wand drawn briskly with a brief crisp blue electrostatic crystal spark crackle, dry close foley",
        1.4, -15.0, False, 12001, DRY_NEG, max_oneshot_dur=1.1,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_WardingRod_Strike.wav",
        "swift arcane brass rod swing discharging a sharp crackling blue lightning zap snap and solid hardwood impact thwack, punchy dry close foley",
        1.4, -15.0, False, 12002, DRY_NEG, max_oneshot_dur=1.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_ThunderMaul_Equip.wav",
        "heavy two-handed runed wrought-iron warhammer hefted into battle stance with a solid leather grip clunk and low deep thunder-rune electrostatic hum, close foley",
        1.6, -15.0, False, 12003, DRY_NEG, max_oneshot_dur=1.3,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_ThunderMaul_Strike.wav",
        "mighty heavy iron warhammer smashing forward with a deep thunderclap lightning crack, crackling electric arc discharge and heavy metallic slam, punchy close foley",
        1.8, -14.5, False, 12004, DEFAULT_NEG, max_oneshot_dur=1.5,
    ),

    # =========================================================================
    # HANDHELD EQUIPMENT: STEAM TIMBER-SAW (TIER 3 CHAINSAW)
    # =========================================================================
    SfxGenSpec(
        "Equipment/SW_FF_SteamSaw_Equip.wav",
        "handheld steampunk brass steam saw starting up, sharp brass pressure valve steam hiss followed by spinning gear clutch engaging into a steady chug, close foley",
        1.8, -15.5, False, 12101, DRY_NEG, max_oneshot_dur=1.6,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_SteamSaw_Idle_Loop.wav",
        "compact handheld brass miniature steam engine idling steadily, gentle rhythmic piston chug-chug and soft warm steam puffing, continuous steady loop",
        8.5, -20.0, True, 12102,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_SteamSaw_Cut_Loop.wav",
        "handheld steam-powered brass circular buzzsaw spinning at full speed tearing cleanly through thick oak timber, pressurized steam roar and crisp rapid wood cutting buzz, continuous loop",
        8.5, -18.5, True, 12103,
    ),

    # =========================================================================
    # HANDHELD EQUIPMENT: ARCANE ARQUEBUS (RUNED MUSKET / RIFLE)
    # =========================================================================
    SfxGenSpec(
        "Equipment/SW_FF_Arquebus_Equip.wav",
        "ornate brass-and-mahogany arcane flintlock arquebus cocked ready, crisp flintlock hammer click, solid wood stock tap and subtle shimmering rune hum, dry close foley",
        1.4, -15.0, False, 12301, DRY_NEG, max_oneshot_dur=1.1,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Arquebus_Fire.wav",
        "punchy arcane brass arquebus musket gunshot firing an energetic crystal slug, crisp black-powder crack blended with tight arcane plasma punch and short crisp barrel tail, dry close recording",
        1.4, -14.5, False, 12302, DRY_NEG, max_oneshot_dur=1.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Arquebus_Reload.wav",
        "ornate brass arquebus breech snapping open, spent crystalline core clinking out, fresh glowing crystal magazine clicking firmly in and brass breech locking shut, close mechanical foley",
        2.4, -15.0, False, 12303, DRY_NEG, max_oneshot_dur=2.2,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Arquebus_Homing.wav",
        "arcane brass arquebus firing a whistling crystal-guided seeker bolt, crisp arcane shot pop followed by brief high shimmering air whistle, close dry foley",
        1.4, -14.5, False, 12304, DRY_NEG, max_oneshot_dur=1.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Arquebus_Turbo.wav",
        "overcharged rapid-fire arcane brass arquebus shot, sharp cracking fiery plasma snap with tight mechanical bolt cycle, ultra dry close foley",
        1.0, -14.5, False, 12305, DRY_NEG, max_oneshot_dur=0.75,
    ),

    # =========================================================================
    # HANDHELD EQUIPMENT: ARCANE GRIMOIRE & ELEMENTAL SPELL ORBS (BELL-FREE THROWS!)
    # =========================================================================
    SfxGenSpec(
        "Equipment/SW_FF_Grimoire_Equip.wav",
        "heavy leather-bound ancient spellbook snapping open, crisp dry parchment pages fluttering rapidly with a subtle warm arcane air shimmer, close dry foley",
        1.4, -15.0, False, 12401, NO_BELL_NEG + ", reverb", max_oneshot_dur=1.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Grimoire_Detonate.wav",
        "arcane grimoire spellbook slamming shut to trigger detonation, sharp resonant rune seal clap and crisp crystal spark snap, punchy close foley",
        1.4, -14.5, False, 12402, DEFAULT_NEG, max_oneshot_dur=1.1,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Spell_Fireball_Cast.wav",
        "flaming fireball orb hurled swiftly through the air, sudden roaring fire ignition burst and crisp rushing flame whoosh, completely bell-free close foley",
        1.4, -14.5, False, 12403, NO_BELL_NEG, max_oneshot_dur=1.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Spell_Venom_Cast.wav",
        "pressurized alchemical poison mist orb thrown swiftly, sharp bubbling acid vapor hiss and swirling toxic air whoosh, completely bell-free close foley",
        1.4, -15.0, False, 12404, NO_BELL_NEG, max_oneshot_dur=1.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Spell_Tempest_Cast.wav",
        "crackling storm lightning orb flung swiftly through wind, sharp rushing gale whip and snappy electrostatic spark burst, completely bell-free close foley",
        1.4, -14.5, False, 12405, NO_BELL_NEG, max_oneshot_dur=1.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Spell_Cluster_Cast.wav",
        "blazing ember cluster orb tossed swiftly, crackling fiery flare whoosh with brisk scattering spark pops, completely bell-free close foley",
        1.4, -14.5, False, 12406, NO_BELL_NEG, max_oneshot_dur=1.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Spell_Nova_Cast.wav",
        "heavy radiant solar fire orb hurled through air, deep surging furnace roar and forceful hot wind rush, completely bell-free close foley",
        1.6, -14.0, False, 12407, NO_BELL_NEG, max_oneshot_dur=1.2,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Spell_Orb_Stick.wav",
        "glowing magical crystal orb adhering solidly to stone rock, crisp glassy crystalline clink and tight rune seal lock hum, close dry foley",
        1.0, -15.5, False, 12408, DRY_NEG, max_oneshot_dur=0.75,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Spell_Detonate_Elemental.wav",
        "powerful arcane elemental fireball explosion detonating, deep punchy concussive boom, roaring fiery blast wave and crackling magical sparks, crisp cinematic foley",
        2.2, -14.0, False, 12409, DEFAULT_NEG, max_oneshot_dur=2.0,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Spell_Detonate_Nova.wav",
        "colossal solar supernova arcane explosion erupting, earth-shaking deep sub-bass shockwave boom, roaring blinding plasma torrent and resonant crystalline cathedral ring tail",
        3.5, -13.5, False, 12410, DEFAULT_NEG, max_oneshot_dur=3.2,
    ),

    # =========================================================================
    # HANDHELD EQUIPMENT: DIVINING COMPASS, HERBAL ELIXIR, ZIPLINE, WINGS, CLOAK, GLIDER
    # =========================================================================
    SfxGenSpec(
        "Equipment/SW_FF_Compass_Ping.wav",
        "single delicate antique brass astrolabe and quartz crystal dowsing chime ping, crisp warm resonant harmonic tap, clean short decay, close studio foley",
        1.1, -16.0, False, 12501, DRY_NEG, max_oneshot_dur=0.70,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Compass_Switch.wav",
        "tactile antique brass compass dial clicking firmly to next notch, crisp dry mechanical brass detent snap, ultra dry close foley",
        0.9, -15.5, False, 12502, DRY_NEG, max_oneshot_dur=0.50,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Elixir_Equip.wav",
        "thick glass apothecary potion flask lifted from leather pouch, gentle liquid slosh inside glass bottle and soft cork creak, dry close foley",
        1.2, -15.5, False, 12503, DRY_NEG, max_oneshot_dur=0.90,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Elixir_Drink.wav",
        "cork popping cleanly out of a glass potion bottle followed by quick refreshing liquid gulp and a gentle warm herbal healing shimmer, close dry foley",
        1.8, -15.0, False, 12504, DRY_NEG, max_oneshot_dur=1.6,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Zipline_Equip.wav",
        "heavy brass pulley trolley hook snapping closed onto a leather grip, crisp metallic brass latch clink, dry close foley",
        1.1, -15.5, False, 12505, DRY_NEG, max_oneshot_dur=0.80,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Zipline_Ride_Loop.wav",
        "fast spinning brass pulley wheel rolling rapidly along a taut overhead iron wire cable, brisk metallic wheel whir, rushing wind and light occasional spark zing, continuous loop",
        8.5, -19.5, True, 12506,
    ),
    SfxGenSpec(
        "Equipment/SW_FF_Glider_Open.wav",
        "large taut woven silk parachute glider canopy snapping briskly open in rushing mountain wind, crisp heavy fabric billow pop and airy whoosh, outdoor close foley",
        1.6, -15.0, False, 12511, DEFAULT_NEG, max_oneshot_dur=1.3,
    ),
)


def _apply_fades(arr: np.ndarray, fade_in_s: float = 0.004, fade_out_s: float = 0.03) -> np.ndarray:
    out = arr.copy()
    fi = min(out.size // 2, max(0, int(round(fade_in_s * SR))))
    fo = min(out.size // 2, max(0, int(round(fade_out_s * SR))))
    if fi > 1:
        t = np.linspace(0.0, 1.0, fi, endpoint=False)
        out[:fi] *= np.sin(0.5 * math.pi * t)
    if fo > 1:
        t = np.linspace(1.0, 0.0, fo, endpoint=False)
        out[-fo:] *= np.sin(0.5 * math.pi * t)
    return out


def _make_seamless_loop(seg: np.ndarray, loop_dur_s: float, xfade_s: float = 1.2) -> np.ndarray:
    L = int(round(loop_dur_s * SR))
    X = int(round(xfade_s * SR))
    if seg.size < L + X:
        # Fallback if slightly short
        X = max(int(0.4 * SR), seg.size - L)
        L = min(L, seg.size - X)
    margin = min(500, max(0, seg.size - (L + X) - 1))
    best_shift = 0
    if margin > 16:
        lo = X
        hi = X + margin
        amp = np.abs(seg[lo:hi]) + np.abs(seg[lo - 1 : hi - 1])
        slope = 2.0 * np.abs(seg[lo:hi] - seg[lo - 1 : hi - 1])
        best_shift = int(np.argmin(amp + slope))
    pre = seg[best_shift : best_shift + X]
    body = seg[best_shift + X : best_shift + X + L].copy()
    t = np.linspace(0.0, 1.0, X, endpoint=False)
    body[L - X :] = body[L - X :] * np.cos(0.5 * math.pi * t) + pre * np.sin(0.5 * math.pi * t)
    return body - np.mean(body)


def _stabilize_loop_seam(arr: np.ndarray, bridge_samples: int = 48) -> np.ndarray:
    out = arr.copy()
    if out.size <= bridge_samples * 4:
        return out
    midpoint = 0.5 * (out[0] + out[-1])
    for k in range(bridge_samples):
        w = 0.5 * (1.0 + math.cos(math.pi * k / float(bridge_samples)))
        out[k] = out[k] * (1.0 - w) + midpoint * w
        out[-1 - k] = out[-1 - k] * (1.0 - w) + midpoint * w
    return out - np.mean(out)


def _soft_limit(arr: np.ndarray, ceiling_db: float = -0.8) -> np.ndarray:
    ceil = 10.0 ** (ceiling_db / 20.0)
    knee = ceil * 0.72
    out = arr.copy()
    abs_x = np.abs(out)
    over = abs_x > knee
    if np.any(over):
        excess = (abs_x[over] - knee) / max(1e-6, ceil - knee)
        compressed = knee + (ceil - knee) * np.tanh(excess)
        out[over] = np.sign(out[over]) * compressed
    peak = float(np.max(np.abs(out)))
    if peak > ceil:
        out *= (ceil * 0.995) / peak
    return out


def _measure_ebur128(samples: np.ndarray) -> float | None:
    f32 = samples.astype(np.float32).tobytes()
    proc = subprocess.run(
        ["ffmpeg", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0",
         "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        input=f32,
        capture_output=True,
        check=True,
    )
    stderr = proc.stderr.decode("utf-8", errors="replace")
    matches = re.findall(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", stderr)
    if not matches:
        return None
    val = float(matches[-1])
    return None if val <= -68.0 else val


def _resample_and_filter_mono(stereo_44k: np.ndarray, src_sr: int, spec: SfxGenSpec) -> np.ndarray:
    """Convert Stable Audio Open float stereo -> 48kHz mono with clean EQ & optional silence trim."""
    mono = np.mean(stereo_44k, axis=-1).astype(np.float32)
    af_parts = [f"highpass=f={spec.highpass_hz:.1f}", f"lowpass=f={spec.lowpass_hz:.1f}"]
    if not spec.is_loop and spec.trim_silence:
        af_parts.append(
            "silenceremove=start_periods=1:start_duration=0.015:start_threshold=-46dB,"
            "areverse,"
            "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-48dB,"
            "areverse"
        )
    af_parts.append(f"aresample={SR}")
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(src_sr), "-ac", "1", "-i", "pipe:0",
         "-af", ",".join(af_parts), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        input=mono.tobytes(),
        capture_output=True,
        check=True,
    )
    arr = np.frombuffer(proc.stdout, dtype=np.float32).astype(np.float64)
    if arr.size < int(0.28 * SR):
        # Guard against over-aggressive silence trimming
        proc2 = subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(src_sr), "-ac", "1", "-i", "pipe:0",
             "-af", f"highpass=f={spec.highpass_hz:.1f},lowpass=f={spec.lowpass_hz:.1f},aresample={SR}",
             "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
            input=mono.tobytes(),
            capture_output=True,
            check=True,
        )
        arr = np.frombuffer(proc2.stdout, dtype=np.float32).astype(np.float64)
    arr = arr - np.mean(arr)
    if not spec.is_loop and spec.max_oneshot_dur > 0.0:
        max_n = int(round(spec.max_oneshot_dur * SR))
        if arr.size > max_n:
            arr = _apply_fades(arr[:max_n], fade_in_s=0.002, fade_out_s=0.08)
    return arr


def _normalize_lufs(samples: np.ndarray, target_lufs: float, is_loop: bool) -> np.ndarray:
    arr = samples.astype(np.float64) - np.mean(samples)
    pk0 = float(np.max(np.abs(arr)))
    if pk0 <= 1e-7:
        raise RuntimeError("Generated silent buffer before normalization")
    if pk0 > 0.95 or pk0 < 0.05:
        arr *= 0.35 / pk0

    dur_s = arr.size / float(SR)
    lufs = _measure_ebur128(arr) if dur_s >= 0.65 else None

    if lufs is not None:
        gain_db = target_lufs - lufs
        if not is_loop:
            gain_db = min(gain_db, 18.0)
        arr *= 10.0 ** (gain_db / 20.0)
    else:
        pk = float(np.max(np.abs(arr)))
        active = arr[np.abs(arr) >= pk * 0.08]
        if active.size < 64:
            active = arr
        rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(active ** 2))) + 1e-12)
        gain_db = min(22.0, (target_lufs - 3.0) - rms_db)
        arr *= 10.0 ** (gain_db / 20.0)

    arr = _soft_limit(arr, ceiling_db=-0.8)

    if is_loop and dur_s >= 1.0:
        lufs2 = _measure_ebur128(arr)
        if lufs2 is not None and abs(target_lufs - lufs2) > 0.35:
            corr_db = max(-6.0, min(6.0, target_lufs - lufs2))
            arr = _soft_limit(arr * (10.0 ** (corr_db / 20.0)), ceiling_db=-0.8)
        arr = _stabilize_loop_seam(arr, 48)
    else:
        arr = _apply_fades(arr, fade_in_s=0.002, fade_out_s=0.025)
    return arr


def _write_pcm16_mono_wav(out_path: Path, samples: np.ndarray) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def verify_spec(spec: SfxGenSpec) -> list[str]:
    errors: list[str] = []
    wav_path = SFX_MASTERED_DIR / spec.rel_out
    if not wav_path.exists():
        return [f"Missing mastered WAV: {spec.rel_out}"]
    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    if sr != SR or ch != 1 or sw != 2:
        errors.append(f"{spec.rel_out}: expected 48kHz/1ch/16bit, got {sr}Hz/{ch}ch/{sw*8}bit")
    dur_s = nframes / float(sr)
    if dur_s < 0.25:
        errors.append(f"{spec.rel_out}: duration too short ({dur_s:.3f}s)")
    if spec.is_loop and dur_s < 8.0:
        errors.append(f"{spec.rel_out}: loop shorter than 8.0s ({dur_s:.2f}s)")
    arr = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    pk_db = 20.0 * math.log10(float(np.max(np.abs(arr))) + 1e-12)
    rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(arr ** 2))) + 1e-12)
    if pk_db > -0.5:
        errors.append(f"{spec.rel_out}: peak {pk_db:.2f} dBFS > -0.5 dBFS")
    if rms_db < -45.0:
        errors.append(f"{spec.rel_out}: near-silent RMS ({rms_db:.2f} dBFS)")
    if spec.is_loop:
        seam_db = 20.0 * math.log10(abs(float(arr[0]) - float(arr[-1])) + 1e-12)
        if seam_db > -45.0:
            errors.append(f"{spec.rel_out}: loop wrap seam step {seam_db:.2f} dBFS > -45 dBFS")
        win_n = int(0.10 * sr)
        if arr.size > win_n * 4:
            r0 = 20.0 * math.log10(float(np.sqrt(np.mean(arr[:win_n] ** 2))) + 1e-12)
            r1 = 20.0 * math.log10(float(np.sqrt(np.mean(arr[-win_n:] ** 2))) + 1e-12)
            if abs(r0 - r1) > 5.0:
                errors.append(f"{spec.rel_out}: loop RMS wrap jump {abs(r0 - r1):.2f} dB > 5.0 dB")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate FantisFactory machine & handheld SFX with Stable Audio Open 1.0.")
    parser.add_argument("--steps", type=int, default=80, help="Diffusion steps (default: 80).")
    parser.add_argument("--filter", type=str, default="", help="Only generate specs whose rel_out contains this substring.")
    parser.add_argument("--resume", action="store_true", help="Skip specs whose mastered WAV already passes QA.")
    parser.add_argument("--verify", action="store_true", help="Run acoustic QA checks after generation.")
    parser.add_argument("--verify-only", action="store_true", help="Only run acoustic QA checks without generating.")
    args = parser.parse_args()

    selected = [s for s in SFX_CATALOG if not args.filter or args.filter in s.rel_out]

    if not args.verify_only:
        import torch
        from diffusers import StableAudioPipeline

        if not torch.cuda.is_available():
            print("Error: CUDA is not available.", file=sys.stderr)
            return 1

        to_build: list[SfxGenSpec] = []
        for spec in selected:
            if args.resume and not verify_spec(spec):
                continue
            to_build.append(spec)

        if to_build:
            cache_dir = os.environ.get("HF_HUB_CACHE")
            if not cache_dir and DEFAULT_HF_CACHE.parent.parent.exists():
                DEFAULT_HF_CACHE.mkdir(parents=True, exist_ok=True)
                cache_dir = str(DEFAULT_HF_CACHE)

            t0 = time.time()
            print(f"Loading {MODEL_ID} on CUDA (float16) for {len(to_build)} SFX assets...", flush=True)
            pipe = StableAudioPipeline.from_pretrained(
                MODEL_ID,
                dtype=torch.float16,
                cache_dir=cache_dir,
            ).to("cuda")
            pipe.set_progress_bar_config(disable=True)
            src_sr = int(getattr(pipe.vae, "sampling_rate", 44100))
            print(f"Model loaded in {time.time() - t0:.1f}s (native sr={src_sr} Hz).", flush=True)

            for idx, spec in enumerate(to_build, start=1):
                t_item = time.time()
                xfade_s = 1.4 if spec.is_loop else 0.0
                # For loops, skip the first 0.8s attack transient so the loop body is 100% steady-state
                preroll_s = 0.8 if spec.is_loop else 0.0
                gen_dur = min(46.5, spec.duration + xfade_s + preroll_s + 0.25)

                out_path = SFX_MASTERED_DIR / spec.rel_out
                errs: list[str] = []
                mastered = np.zeros(1, dtype=np.float64)
                for attempt in range(3):
                    seed_try = spec.seed + attempt * 777
                    gen = torch.Generator("cuda").manual_seed(seed_try)
                    with torch.inference_mode():
                        result = pipe(
                            prompt=spec.prompt,
                            negative_prompt=spec.negative,
                            num_inference_steps=args.steps,
                            audio_end_in_s=gen_dur,
                            num_waveforms_per_prompt=1,
                            generator=gen,
                        )
                    audio = result.audios[0].T.float().cpu().numpy()
                    if audio.ndim == 1:
                        audio = np.stack([audio, audio], axis=-1)
                    audio = np.clip(audio, -1.0, 1.0)
                    exp_n = int(round(gen_dur * src_sr))
                    if audio.shape[0] > exp_n:
                        audio = audio[:exp_n]

                    if spec.is_loop:
                        drop_n = int(round(preroll_s * src_sr))
                        if audio.shape[0] > drop_n + int((spec.duration + xfade_s) * src_sr):
                            audio = audio[drop_n:]

                    mono_48k = _resample_and_filter_mono(audio, src_sr, spec)
                    if spec.is_loop:
                        mono_48k = _make_seamless_loop(mono_48k, spec.duration, xfade_s=xfade_s)

                    mastered = _normalize_lufs(mono_48k, spec.target_lufs, spec.is_loop)
                    _write_pcm16_mono_wav(out_path, mastered)
                    errs = verify_spec(spec)
                    if not errs:
                        break
                    print(f"    retry {attempt + 1} for {spec.rel_out} ({errs[0]})", flush=True)

                pk_db = 20.0 * math.log10(float(np.max(np.abs(mastered))) + 1e-12)
                dur_s = mastered.size / float(SR)
                status = "OK" if not errs else f"WARN: {errs[0]}"
                print(
                    f"[{idx:02d}/{len(to_build):02d}] {spec.rel_out:48s} "
                    f"dur={dur_s:5.2f}s peak={pk_db:6.2f}dBFS ({time.time() - t_item:.1f}s) {status}",
                    flush=True,
                )
        else:
            print("All selected SFX assets already pass QA (--resume).", flush=True)

    if args.verify or args.verify_only:
        all_errors: list[str] = []
        for spec in SFX_CATALOG:
            all_errors.extend(verify_spec(spec))
        if all_errors:
            for e in all_errors:
                print(f"[FAIL] {e}", file=sys.stderr)
            return 1
        print(f"[OK] Verified all {len(SFX_CATALOG)} Stable Audio SFX WAVs (48kHz PCM16 mono, peak <= -0.5 dBFS, loop seams < -45 dBFS).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
