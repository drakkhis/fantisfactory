#!/usr/bin/env python3
"""
Download verified CC0 / CC-BY 3.0 / CC-BY 4.0 real-world acoustic SFX recordings
and royalty-free medieval Boombox music tracks for FantisFactory, and generate
assets/audio/LICENSES.md with full creator attribution.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path

import requests
import urllib3.util.connection as urllib3_cn

# Force IPv4 so hosts with flaky IPv6 TLS (e.g. incompetech.com) connect reliably.
urllib3_cn.allowed_gai_family = lambda: socket.AF_INET

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
AUDIO_ROOT = REPO_ROOT / "assets" / "audio"
SFX_RAW_DIR = AUDIO_ROOT / "sfx_raw"
BOOMBOX_RAW_DIR = AUDIO_ROOT / "boombox_raw"
LICENSES_PATH = AUDIO_ROOT / "LICENSES.md"

USER_AGENT = "FantisFactory-AudioFetcher/1.0 (+https://github.com/drakkhis/FantisFactory)"


@dataclass(frozen=True)
class AudioSourceSpec:
    filename: str
    category: str  # "sfx" or "boombox"
    title: str
    artist: str
    license_name: str
    source_page: str
    download_url: str
    extract_subdir: str | None = None
    notes: str = ""


SFX_SOURCES: tuple[AudioSourceSpec, ...] = (
    # --- Bells (Keep Guild Bell, Spire Send-Off, MAM Complete) ---
    AudioSourceSpec(
        filename="cloche_sainte_marie.ogg",
        category="sfx",
        title="Cloche de l'Eglise de Sainte-Marie-des-Batignolles",
        artist="milo",
        license_name="CC0 1.0",
        source_page="https://commons.wikimedia.org/wiki/File:Cloche_de_l%27Eglise_de_Sainte-Marie-des-Batignolles.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/6/61/Cloche_de_l%27Eglise_de_Sainte-Marie-des-Batignolles.ogg",
        notes="Real bronze church bell toll (Keep distant guild bell & Spire send-off)",
    ),
    AudioSourceSpec(
        filename="zajeci_church_bell.ogg",
        category="sfx",
        title="Zajeci zvony kostel 2025",
        artist="Nostrifikator",
        license_name="CC0 1.0",
        source_page="https://commons.wikimedia.org/wiki/File:Zajeci_zvony_kostel_2025.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/3/31/Zajeci_zvony_kostel_2025.ogg",
        notes="Real village tower bell chime",
    ),
    AudioSourceSpec(
        filename="clock_chime_handbells.wav",
        category="sfx",
        title="Clock Chime / Handbells / Vibes",
        artist="gsb1039",
        license_name="CC0 1.0",
        source_page="https://commons.wikimedia.org/wiki/File:415061_gsb1039_clock-chime-tubebells-handbells-vibes.wav",
        download_url="https://upload.wikimedia.org/wikipedia/commons/0/01/415061_gsb1039_clock-chime-tubebells-handbells-vibes.wav",
        notes="Warm resonant chime & harmonic chord (MAM Complete, Aether Capacitor, Spire harmonic)",
    ),
    AudioSourceSpec(
        filename="bell_sounds_marcelo.mp3",
        category="sfx",
        title="Bell Sounds",
        artist="Marcelo Fernandez (marcelofg55)",
        license_name="CC BY 3.0",
        source_page="https://opengameart.org/content/bell-sounds",
        download_url="https://opengameart.org/sites/default/files/Bell%20Sounds.mp3",
        notes="Acoustic bell hits",
    ),

    # --- Woodcutter's Axe, Timber Chopping, Foliage, Wood & Metal Foley ---
    AudioSourceSpec(
        filename="chopping_tree_rockseller.ogg",
        category="sfx",
        title="Chopping tree",
        artist="rockseller",
        license_name="CC BY 3.0",
        source_page="https://opengameart.org/content/chopping-tree",
        download_url="https://opengameart.org/sites/default/files/choppingtree.ogg",
        notes="Real axe wood chop impacts",
    ),
    AudioSourceSpec(
        filename="chop_tree_fall_kheetor.ogg",
        category="sfx",
        title="tree chop fall thud",
        artist="kheetor",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/tree-chop-fall-thud",
        download_url="https://opengameart.org/sites/default/files/chop-tree-fall.ogg",
        notes="Tree chop, trunk crack, and falling timber thud",
    ),
    AudioSourceSpec(
        filename="100_cc0_wood_metal.zip",
        category="sfx",
        title="100 CC0 metal and wood SFX",
        artist="Barina",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/100-cc0-metal-and-wood-sfx",
        download_url="https://opengameart.org/sites/default/files/100-CC0-wood-metal-SFX.zip",
        extract_subdir="100_wood_metal",
        notes="Wood impacts, metallic clanks, swings, and mechanical clacks",
    ),
    AudioSourceSpec(
        filename="wood_and_metal_vol2.zip",
        category="sfx",
        title="Wood and Metal Sound Effects: Volume 2",
        artist="NoirPhantom89",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/wood-and-metal-sound-effects-volume-2",
        download_url="https://opengameart.org/sites/default/files/wood_and_metal_vol.2_0.zip",
        extract_subdir="wood_metal_v2",
        notes="Hardwood knocks, iron latches, and stone/wood strikes",
    ),
    AudioSourceSpec(
        filename="qubodup_rustle.7z",
        category="sfx",
        title="20 Rustles of dry leaves",
        artist="Creation Adventurer (qubodup)",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/20-rustles-dry-leaves",
        download_url="https://opengameart.org/sites/default/files/qubodup-rustle.7z",
        extract_subdir="rustle",
        notes="Dry leaf/straw rustles (Axe brush clear & Haystack Landing Pad)",
    ),
    AudioSourceSpec(
        filename="kdd_different_steps.zip",
        category="sfx",
        title="Different steps on wood, stone, leaves, gravel and mud",
        artist="qubodup",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/different-steps-on-wood-stone-leaves-gravel-and-mud",
        download_url="https://opengameart.org/sites/default/files/%5Bkdd%5DDifferentSteps_0.zip",
        extract_subdir="steps",
        notes="Gravel/earth crunch & wood/stone textures",
    ),

    # --- Fire & Hearths ---
    AudioSourceSpec(
        filename="campfire_glaneur.ogg",
        category="sfx",
        title="Campfire sound ambience",
        artist="Glaneur de sons",
        license_name="CC BY 3.0",
        source_page="https://commons.wikimedia.org/wiki/File:Campfire_sound_ambience.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/b/b1/Campfire_sound_ambience.ogg",
        notes="Natural wood fire crackle",
    ),
    AudioSourceSpec(
        filename="fireplace_starninjas.wav",
        category="sfx",
        title="Fireplace Sound loop",
        artist="StarNinjas",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/fireplace-sound-loop",
        download_url="https://opengameart.org/sites/default/files/fire.wav",
        notes="Hearth fire loop",
    ),
    AudioSourceSpec(
        filename="fire_crackling_stoner.wav",
        category="sfx",
        title="Fire Crackling",
        artist="Stoner Games",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/fire-crackling",
        download_url="https://opengameart.org/sites/default/files/fire-1.wav",
        notes="Crisp ember pops & fire crackle",
    ),

    # --- Forge, Bellows, Foundry, Anvil & Hammering (Work With Sounds CC BY 4.0 + OGA) ---
    AudioSourceSpec(
        filename="wws_fire_of_the_forge.ogg",
        category="sfx",
        title="WWS Fireoftheforge",
        artist="Work With Sounds / La Fonderie",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Fireoftheforge.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/0/01/WWS_Fireoftheforge.ogg",
        notes="Real coal forge roar",
    ),
    AudioSourceSpec(
        filename="wws_blacksmith_bellows.ogg",
        category="sfx",
        title="WWS Smithyblacksmithbellows1",
        artist="Work With Sounds / Museum of Municipal Engineering",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Smithyblacksmithbellows1.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/c/c4/WWS_Smithyblacksmithbellows1.ogg",
        notes="Real leather blacksmith bellows",
    ),
    AudioSourceSpec(
        filename="wws_blower_forge.ogg",
        category="sfx",
        title="WWS Bloweroftheforge",
        artist="Work With Sounds / La Fonderie",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Bloweroftheforge.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/f/f2/WWS_Bloweroftheforge.ogg",
        notes="Forge air draft roar",
    ),
    AudioSourceSpec(
        filename="wws_cer_furnace.ogg",
        category="sfx",
        title="WWS CERannealingfurnace",
        artist="Work With Sounds / Technical Museum of Slovenia",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_CERannealingfurnace.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/d/de/WWS_CERannealingfurnace.ogg",
        notes="Furnace burner bed (Guild Tribute Kiln)",
    ),
    AudioSourceSpec(
        filename="wws_smithy_forging.ogg",
        category="sfx",
        title="WWS Smithysteelforging2",
        artist="Work With Sounds / Museum of Municipal Engineering",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Smithysteelforging2.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/5/50/WWS_Smithysteelforging2.ogg",
        notes="Real steel hammer forging",
    ),
    AudioSourceSpec(
        filename="wws_spring_hammer_small.ogg",
        category="sfx",
        title="WWS Mechanicalspringhammersmaller",
        artist="Work With Sounds / Technical Museum of Slovenia",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Mechanicalspringhammersmaller.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/0/09/WWS_Mechanicalspringhammersmaller.ogg",
        notes="Mechanical drop-hammer rhythm (Cobble & Gear Mason)",
    ),

    # --- Woodworking, Sawmills, Mills, Waterwheels, Wooden Gears ---
    AudioSourceSpec(
        filename="wws_wheelwright_saw.ogg",
        category="sfx",
        title="WWS Wheelwrightwoodsaw",
        artist="Work With Sounds / Museum of Municipal Engineering",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Wheelwrightwoodsaw.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/2/2d/WWS_Wheelwrightwoodsaw.ogg",
        notes="Real manual handsaw cutting timber",
    ),
    AudioSourceSpec(
        filename="wws_horizontal_gangsaw.ogg",
        category="sfx",
        title="WWS Horizontalgangsaw",
        artist="Work With Sounds / Konrad Gutkowski",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Horizontalgangsaw.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/2/24/WWS_Horizontalgangsaw.ogg",
        notes="1910s mechanical reciprocating sawmill",
    ),
    AudioSourceSpec(
        filename="wws_wooden_bevel_gear_mono.ogg",
        category="sfx",
        title="WWS Woddenbevelgearmonorecording",
        artist="Work With Sounds / Torsten Nilsson",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Woddenbevelgearmonorecording.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/5/5a/WWS_Woddenbevelgearmonorecording.ogg",
        notes="Real wooden mill bevel gears",
    ),
    AudioSourceSpec(
        filename="wws_wooden_bevel_gear.ogg",
        category="sfx",
        title="WWS Woddenbevelgear",
        artist="Work With Sounds / Torsten Nilsson",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Woddenbevelgear.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/4/43/WWS_Woddenbevelgear.ogg",
        notes="Full mill wooden gear building soundscape",
    ),
    AudioSourceSpec(
        filename="wws_waterwheel.ogg",
        category="sfx",
        title="WWS Waterwheel",
        artist="Work With Sounds / Torsten Nilsson",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Waterwheel.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/9/96/WWS_Waterwheel.ogg",
        notes="Real overshot waterwheel paddle splashes",
    ),
    AudioSourceSpec(
        filename="wws_floating_mill_waterwheel.ogg",
        category="sfx",
        title="WWS FloatingmillwaterwheelIslandofLove",
        artist="Work With Sounds / Technical Museum of Slovenia",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_FloatingmillwaterwheelIslandofLove.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/c/c2/WWS_FloatingmillwaterwheelIslandofLove.ogg",
        notes="Floating waterwheel wooden paddles & river flow",
    ),
    AudioSourceSpec(
        filename="wws_wheelwright_chiseling.ogg",
        category="sfx",
        title="WWS Wheelwrightwoodchiseling",
        artist="Work With Sounds / Museum of Municipal Engineering",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Wheelwrightwoodchiseling.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/7/7d/WWS_Wheelwrightwoodchiseling.ogg",
        notes="Wood/stone chiseling taps",
    ),
    AudioSourceSpec(
        filename="wws_wooden_barrel.ogg",
        category="sfx",
        title="WWS Woodenbarrel",
        artist="Work With Sounds / La Fonderie",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Woodenbarrel.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/c/c6/WWS_Woodenbarrel.ogg",
        notes="Rolling wooden barrel on stone/wood floor (Mk.1 Wooden Rollers)",
    ),
    AudioSourceSpec(
        filename="wws_bucket_chain.ogg",
        category="sfx",
        title="WWS Bucketchain",
        artist="Work With Sounds / Konrad Gutkowski",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Bucketchain.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/d/dd/WWS_Bucketchain.ogg",
        notes="Iron chain and plate clink conveyor",
    ),
    AudioSourceSpec(
        filename="wws_crankwheel.ogg",
        category="sfx",
        title="WWS Crankwheel",
        artist="Work With Sounds / Konrad Gutkowski",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Crankwheel.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/7/76/WWS_Crankwheel.ogg",
        notes="Hand-cranked mechanical wheel",
    ),

    # --- Steam Engines, Boilers, Clocks, Wind & Pneumatic ---
    AudioSourceSpec(
        filename="wws_shoveling_coal_boiler.ogg",
        category="sfx",
        title="WWS Shovelingcoalintheboiler",
        artist="Work With Sounds / Torsten Nilsson",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Shovelingcoalintheboiler.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/a/a6/WWS_Shovelingcoalintheboiler.ogg",
        notes="Real steam tug coal boiler firebox & stoking",
    ),
    AudioSourceSpec(
        filename="wws_steam_release.ogg",
        category="sfx",
        title="WWS SteamlocomotiveS06-018Steamrelease",
        artist="Work With Sounds / Technical Museum of Slovenia",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_SteamlocomotiveS06-018Steamrelease.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/6/62/WWS_SteamlocomotiveS06-018Steamrelease.ogg",
        notes="Real pressurized boiler steam release hiss",
    ),
    AudioSourceSpec(
        filename="wws_steam_winding_piston.ogg",
        category="sfx",
        title="WWS Steamwindingenginepiston",
        artist="Work With Sounds / Museum of Municipal Engineering",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Steamwindingenginepiston.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/8/80/WWS_Steamwindingenginepiston.ogg",
        notes="Real rhythmic steam engine piston chug",
    ),
    AudioSourceSpec(
        filename="wws_steam_winding_soundscape.ogg",
        category="sfx",
        title="WWS Steamwindingenginesoundscape",
        artist="Work With Sounds / Museum of Municipal Engineering",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Steamwindingenginesoundscape.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/4/4d/WWS_Steamwindingenginesoundscape.ogg",
        notes="Real steam engine flywheel & hall ambiance",
    ),
    AudioSourceSpec(
        filename="wws_grand_junction_beam_engine.ogg",
        category="sfx",
        title="WWS TheGrandJunction90inchengine",
        artist="Work With Sounds / Torsten Nilsson",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_TheGrandJunction90inchengine.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/a/a3/WWS_TheGrandJunction90inchengine.ogg",
        notes="Historic 19th-century compound beam steam engine",
    ),
    AudioSourceSpec(
        filename="wws_steam_engine_three_cyl.ogg",
        category="sfx",
        title="WWS Steamengineandsignalbell",
        artist="Work With Sounds / Konrad Gutkowski",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Steamengineandsignalbell.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/3/3a/WWS_Steamengineandsignalbell.ogg",
        notes="Three-cylinder steam engine loop",
    ),
    AudioSourceSpec(
        filename="wws_pump.ogg",
        category="sfx",
        title="WWS Pump",
        artist="Work With Sounds / La Fonderie",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Pump.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/2/2f/WWS_Pump.ogg",
        notes="Real hydraulic mechanical liquid pump",
    ),
    AudioSourceSpec(
        filename="wws_cope_tower_clock.ogg",
        category="sfx",
        title="WWS GampFCopetowerclock",
        artist="Work With Sounds / Museum of Municipal Engineering",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_GampFCopetowerclock.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/a/a4/WWS_GampFCopetowerclock.ogg",
        notes="Real brass G&F Cope tower clockwork gear escapement",
    ),
    AudioSourceSpec(
        filename="wws_wall_clock_ticking.ogg",
        category="sfx",
        title="WWS Wallclockwithweightticking",
        artist="Work With Sounds / Technical Museum of Slovenia",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Wallclockwithweightticking.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/0/07/WWS_Wallclockwithweightticking.ogg",
        notes="Crisp mechanical clock escapement ticks",
    ),
    AudioSourceSpec(
        filename="wws_pneumatic_drill.ogg",
        category="sfx",
        title="WWS Pneumaticdrill",
        artist="Work With Sounds / Technical Museum of Slovenia",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Pneumaticdrill.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/1/1e/WWS_Pneumaticdrill.ogg",
        notes="Heavy rock drill bore (Deep-Core Drill)",
    ),
    AudioSourceSpec(
        filename="wws_woodchips_pneumatic.ogg",
        category="sfx",
        title="WWS Woodchipstransporter",
        artist="Work With Sounds / Torsten Nilsson",
        license_name="CC BY 4.0",
        source_page="https://commons.wikimedia.org/wiki/File:WWS_Woodchipstransporter.ogg",
        download_url="https://upload.wikimedia.org/wikipedia/commons/4/4b/WWS_Woodchipstransporter.ogg",
        notes="Real pneumatic air-pipe transport rush",
    ),
    AudioSourceSpec(
        filename="steam_hisses.zip",
        category="sfx",
        title="Steam release sounds",
        artist="XilliX",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/steam-release-sounds",
        download_url="https://opengameart.org/sites/default/files/steam_hisses.zip",
        extract_subdir="steam_hisses",
        notes="Pressurized steam vents",
    ),
    AudioSourceSpec(
        filename="wind_whoosh_loop.ogg",
        category="sfx",
        title="wind whoosh loop",
        artist="SketchMan3",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/wind-whoosh-loop",
        download_url="https://opengameart.org/sites/default/files/wind%20woosh%20loop.ogg",
        notes="Wind gusts (Windmill sails & Pneumatic Tube travel)",
    ),
    AudioSourceSpec(
        filename="wind_pack.zip",
        category="sfx",
        title="Wind",
        artist="WolfTech",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/wind",
        download_url="https://opengameart.org/sites/default/files/wind.zip",
        extract_subdir="wind_pack",
        notes="Outdoor wind ambiance",
    ),
    AudioSourceSpec(
        filename="sfx_loops_rubberduck.zip",
        category="sfx",
        title="30 CC0 SFX loops",
        artist="rubberduck",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/30-cc0-sfx-loops",
        download_url="https://opengameart.org/sites/default/files/sfx_loops.zip",
        extract_subdir="sfx_loops",
        notes="Clean mechanical, fire, saw & whoosh loops",
    ),
)


BOOMBOX_SOURCES: tuple[AudioSourceSpec, ...] = (
    AudioSourceSpec(
        filename="01_The_Old_Tower_Inn.mp3",
        category="boombox",
        title="The Old Tower Inn",
        artist="RandomMind",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/medieval-the-old-tower-inn",
        download_url="https://opengameart.org/sites/default/files/The_Old_Tower_Inn_1.mp3",
        notes="Cozy medieval tavern lute & recorder",
    ),
    AudioSourceSpec(
        filename="02_Market_Day.mp3",
        category="boombox",
        title="Market Day",
        artist="RandomMind",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/medieval-market-day",
        download_url="https://opengameart.org/sites/default/files/Market_Day.mp3",
        notes="Upbeat medieval town folk tune",
    ),
    AudioSourceSpec(
        filename="03_The_Bards_Tale.mp3",
        category="boombox",
        title="The Bard's Tale",
        artist="RandomMind",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/medieval-the-bards-tale",
        download_url="https://opengameart.org/sites/default/files/The_Bards_Tale_1.mp3",
        notes="Storytelling harp & lute instrumental",
    ),
    AudioSourceSpec(
        filename="04_Minstrel_Dance.mp3",
        category="boombox",
        title="Minstrel Dance",
        artist="RandomMind",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/medieval-minstrel-dance",
        download_url="https://opengameart.org/sites/default/files/Minstrel_Dance_0.mp3",
        notes="Lively festival court dance",
    ),
    AudioSourceSpec(
        filename="05_Minstrel_Guild.mp3",
        category="boombox",
        title="Minstrel Guild",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100840",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Minstrel%20Guild.mp3",
        notes="Shawm, recorder, fiddle, pipes & percussion (ISRC USUAN1100840)",
    ),
    AudioSourceSpec(
        filename="06_The_Britons.mp3",
        category="boombox",
        title="The Britons",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100841",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/The%20Britons.mp3",
        notes="Medieval tavern lute, flute, recorder & drums (ISRC USUAN1100841)",
    ),
    AudioSourceSpec(
        filename="07_Midnight_Tale.mp3",
        category="boombox",
        title="Midnight Tale",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1400023",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Midnight%20Tale.mp3",
        notes="Warm acoustic lute & guitar fireside ballad (ISRC USUAN1400023)",
    ),
    # --- Tape 2: Bard's Guild — Hearth & Tavern Ballads (7 tracks) ---
    AudioSourceSpec(
        filename="t2_01_Master_of_the_Feast.mp3",
        category="boombox",
        title="Master of the Feast",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1400019",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Master%20of%20the%20Feast.mp3",
        notes="Lively tavern feasting — crumhorns, lute, zither & drums",
    ),
    AudioSourceSpec(
        filename="t2_02_Village_Consort.mp3",
        category="boombox",
        title="Village Consort",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100843",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Village%20Consort.mp3",
        notes="Relaxed medieval village guitar, recorders & gemshorn",
    ),
    AudioSourceSpec(
        filename="t2_03_Folk_Round.mp3",
        category="boombox",
        title="Folk Round",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100357",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Folk%20Round.mp3",
        notes="Medieval campfire round — violin, recorder, guitar & accordion",
    ),
    AudioSourceSpec(
        filename="t2_04_Kings_Feast.mp3",
        category="boombox",
        title="King's Feast",
        artist="RandomMind",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/medieval-kings-feast",
        download_url="https://opengameart.org/sites/default/files/Kings_Feast.mp3",
        notes="Grand celebratory royal banquet brass & strings",
    ),
    AudioSourceSpec(
        filename="t2_05_Harvest_Season.mp3",
        category="boombox",
        title="Harvest Season",
        artist="RandomMind",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/medieval-harvest-season",
        download_url="https://opengameart.org/sites/default/files/harvestseason_1.mp3",
        notes="Warm rustic medieval countryside melody",
    ),
    AudioSourceSpec(
        filename="t2_06_Pippin_the_Hunchback.mp3",
        category="boombox",
        title="Pippin the Hunchback",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1400005",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Pippin%20the%20Hunchback.mp3",
        notes="Lively medieval lute, flute, guitar & roving bard tavern drums",
    ),
    AudioSourceSpec(
        filename="t2_07_Celtic_Impulse.mp3",
        category="boombox",
        title="Celtic Impulse",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100297",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Celtic%20Impulse.mp3",
        notes="Hammered dulcimer, harp, bouzouki & tin whistle",
    ),
    # --- Tape 3: Artificer's Guild — Clockwork & Brassworks (6 tracks) ---
    AudioSourceSpec(
        filename="t3_01_Industrial_Revolution.mp3",
        category="boombox",
        title="Industrial Revolution",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100811",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Industrial%20Revolution.mp3",
        notes="Steampunk orchestral — pipe organ, cello, trombones, tubas & percussion",
    ),
    AudioSourceSpec(
        filename="t3_02_Gaslamp_Funworks.mp3",
        category="boombox",
        title="Gaslamp Funworks",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100826",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Gaslamp%20Funworks.mp3",
        notes="Whimsical Victorian steampunk workshop — brass, organ & glockenspiel",
    ),
    AudioSourceSpec(
        filename="t3_03_Professor_Umlaut.mp3",
        category="boombox",
        title="Professor Umlaut",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1500037",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Professor%20Umlaut.mp3",
        notes="Fast mad-artificer clockwork strings & xylophone",
    ),
    AudioSourceSpec(
        filename="t3_04_Theory_of_Machines.mp3",
        category="boombox",
        title="Theory of Machines",
        artist="Scott Buckley",
        license_name="CC BY 4.0",
        source_page="https://www.scottbuckley.com.au/library/theory-of-machines/",
        download_url="https://www.scottbuckley.com.au/library/wp-content/uploads/2017/02/sb_theoryofmachines.mp3",
        notes="Driving mechanical/industrial orchestral clockwork groove",
    ),
    AudioSourceSpec(
        filename="t3_05_Juggernaut.mp3",
        category="boombox",
        title="Juggernaut",
        artist="Scott Buckley",
        license_name="CC BY 4.0",
        source_page="https://www.scottbuckley.com.au/library/juggernaut/",
        download_url="https://www.scottbuckley.com.au/library/wp-content/uploads/2022/07/Juggernaut.mp3",
        notes="Heavy chugging strings & booming brass — steam locomotive / forge energy",
    ),
    AudioSourceSpec(
        filename="t3_06_Three_Sheets_to_the_Wind.mp3",
        category="boombox",
        title="Three Sheets to the Wind",
        artist="Scott Buckley",
        license_name="CC BY 4.0",
        source_page="https://www.scottbuckley.com.au/library/three-sheets-to-the-wind/",
        download_url="https://www.scottbuckley.com.au/library/wp-content/uploads/2023/03/ThreeSheetsToTheWind.mp3",
        notes="Jaunty airship-crew / dockyard brass & strings",
    ),
    # --- Tape 4: Collegium Arcana — Sanctum & Starfire (6 tracks) ---
    AudioSourceSpec(
        filename="t4_01_Angevin.mp3",
        category="boombox",
        title="Angevin",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1200110",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Angevin.mp3",
        notes="Graceful Renaissance flute, lute & ethereal choir",
    ),
    AudioSourceSpec(
        filename="t4_02_Lord_of_the_Land.mp3",
        category="boombox",
        title="Lord of the Land",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1400022",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Lord%20of%20the%20Land.mp3",
        notes="Mysterious medieval exploration — lute, flute & drums",
    ),
    AudioSourceSpec(
        filename="t4_03_Magic_Forest.mp3",
        category="boombox",
        title="Magic Forest",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100637",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Magic%20Forest.mp3",
        notes="Enchanted cello, violin & arcane shimmer",
    ),
    AudioSourceSpec(
        filename="t4_04_Enchanted_Valley.mp3",
        category="boombox",
        title="Enchanted Valley",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1200093",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Enchanted%20Valley.mp3",
        notes="Celesta, flutes, clarinets & soaring magical strings",
    ),
    AudioSourceSpec(
        filename="t4_05_Teller_of_the_Tales.mp3",
        category="boombox",
        title="Teller of the Tales",
        artist="Kevin MacLeod",
        license_name="CC BY 4.0",
        source_page="https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1600049",
        download_url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Teller%20of%20the%20Tales.mp3",
        notes="Intimate ancient plucked lute/guitar duet",
    ),
    AudioSourceSpec(
        filename="t4_06_Rising_Moon.mp3",
        category="boombox",
        title="Rising Moon",
        artist="RandomMind",
        license_name="CC0 1.0",
        source_page="https://opengameart.org/content/fantasy-rising-moon",
        download_url="https://opengameart.org/sites/default/files/Rising_Moon.mp3",
        notes="Serene nocturnal fantasy ambience",
    ),
)


def download_file(sess: requests.Session, url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return
    if "wikimedia.org" in url:
        time.sleep(2.5)
    for attempt in range(5):
        try:
            r = sess.get(url, timeout=60, allow_redirects=True)
            if r.status_code == 429:
                retry_after = int(r.headers.get("Retry-After", str(5 * (attempt + 1))))
                time.sleep(max(retry_after, 3))
                continue
            r.raise_for_status()
            if len(r.content) < 512:
                raise RuntimeError(f"Suspiciously small payload ({len(r.content)} B) from {url}")
            dest.write_bytes(r.content)
            return
        except Exception as exc:
            if attempt == 4:
                raise RuntimeError(f"Failed downloading {url}: {exc}") from exc
            time.sleep(3.0 * (attempt + 1))


def extract_archive(archive_path: Path, out_dir: Path) -> None:
    if out_dir.exists() and any(out_dir.rglob("*")):
        return
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = archive_path.suffix.lower()
    if suffix == ".zip":
        with zipfile.ZipFile(archive_path) as zf:
            zf.extractall(out_dir)
    elif suffix == ".7z":
        exe = shutil.which("7z") or shutil.which("7za") or shutil.which("bsdtar")
        if not exe:
            raise RuntimeError(f"No 7z extractor installed for {archive_path}")
        if Path(exe).name == "bsdtar":
            subprocess.run([exe, "-xf", str(archive_path), "-C", str(out_dir)], check=True)
        else:
            subprocess.run([exe, "x", "-y", f"-o{out_dir}", str(archive_path)], check=True, stdout=subprocess.DEVNULL)


def write_licenses_md(all_specs: list[AudioSourceSpec]) -> None:
    lines: list[str] = [
        "# FantisFactory Audio Sources & Attribution",
        "",
        "All sound effects and Boombox music shipped with FantisFactory are sourced exclusively from verified **CC0 1.0 (Public Domain)**, **CC BY 3.0**, or **CC BY 4.0** real-world acoustic recordings and royalty-free medieval compositions.",
        "",
        "## Boombox Mixtape — *Bard's Guild: Songs of the Realm*",
        "",
        "| Track | Title | Artist / Composer | License | Source |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for idx, spec in enumerate([s for s in all_specs if s.category == "boombox"], start=1):
        lines.append(
            f"| {idx:02d} | {spec.title} | {spec.artist} | {spec.license_name} | [{spec.source_page}]({spec.source_page}) |"
        )

    lines.extend([
        "",
        "### Required CC-BY 4.0 Music Attribution Notices",
        "- Kevin MacLeod tracks (*\"Minstrel Guild\"*, *\"The Britons\"*, *\"Midnight Tale\"*, *\"Master of the Feast\"*, *\"Village Consort\"*, *\"Folk Round\"*, *\"Pippin the Hunchback\"*, *\"Celtic Impulse\"*, *\"Industrial Revolution\"*, *\"Gaslamp Funworks\"*, *\"Professor Umlaut\"*, *\"Angevin\"*, *\"Lord of the Land\"*, *\"Magic Forest\"*, *\"Enchanted Valley\"*, *\"Teller of the Tales\"*) by **Kevin MacLeod** ([incompetech.com](https://incompetech.com)) — Licensed under **Creative Commons: By Attribution 4.0** ([creativecommons.org/licenses/by/4.0/](https://creativecommons.org/licenses/by/4.0/)).",
        "- *\"Theory of Machines\"*, *\"Juggernaut\"*, and *\"Three Sheets to the Wind\"* by **Scott Buckley** ([scottbuckley.com.au](https://www.scottbuckley.com.au)) — Released under **Creative Commons: By Attribution 4.0** ([creativecommons.org/licenses/by/4.0/](https://creativecommons.org/licenses/by/4.0/)).",
        "- *\"The Old Tower Inn\"*, *\"Market Day\"*, *\"The Bard's Tale\"*, *\"Minstrel Dance\"*, *\"King's Feast\"*, *\"Harvest Season\"*, and *\"Rising Moon\"* by **RandomMind** — Dedicated to the public domain under **CC0 1.0 Universal**.",
        "",
        "## Acoustic Foley & Historic Machine Recordings (`sfx_raw`)",
        "",
        "| File | Title | Artist / Institution | License | Notes | Source |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ])
    for spec in [s for s in all_specs if s.category == "sfx"]:
        lines.append(
            f"| `{spec.filename}` | {spec.title} | {spec.artist} | {spec.license_name} | {spec.notes} | [Link]({spec.source_page}) |"
        )

    lines.append("")
    LICENSES_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch verified CC0/CC-BY audio sources for FantisFactory.")
    parser.add_argument("--verify-only", action="store_true", help="Only verify files & LICENSES.md already exist.")
    args = parser.parse_args()

    all_specs = list(SFX_SOURCES) + list(BOOMBOX_SOURCES)
    SFX_RAW_DIR.mkdir(parents=True, exist_ok=True)
    BOOMBOX_RAW_DIR.mkdir(parents=True, exist_ok=True)

    if not args.verify_only:
        sess = requests.Session()
        sess.headers.update({"User-Agent": USER_AGENT})
        for i, spec in enumerate(all_specs, start=1):
            base_dir = SFX_RAW_DIR if spec.category == "sfx" else BOOMBOX_RAW_DIR
            dest = base_dir / spec.filename
            existed = dest.exists() and dest.stat().st_size > 0
            print(f"[{i:02d}/{len(all_specs):02d}] {'SKIP' if existed else 'GET ':4s} {spec.category}/{spec.filename}")
            download_file(sess, spec.download_url, dest)
            if spec.extract_subdir:
                extract_archive(dest, base_dir / spec.extract_subdir)

    missing = []
    for spec in all_specs:
        base_dir = SFX_RAW_DIR if spec.category == "sfx" else BOOMBOX_RAW_DIR
        dest = base_dir / spec.filename
        if not dest.exists() or dest.stat().st_size == 0:
            missing.append(str(dest))
    if missing:
        raise RuntimeError(f"Missing downloaded audio files: {missing}")

    write_licenses_md(all_specs)
    print(f"Verified {len(SFX_SOURCES)} SFX packs/recordings and {len(BOOMBOX_SOURCES)} Boombox tracks.")
    print(f"Wrote {LICENSES_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
