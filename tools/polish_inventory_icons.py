#!/usr/bin/env python3
"""
Overhaul FantisFactory inventory & UI icons for unmistakable silhouette and
color readability on Satisfactory's light-grey inventory slots:

  Pass 1 (--pass1-blender):
    Headless Blender Cycles re-render of ~45 core Tier 0-4 & MAM inventory items
    directly from their existing .blend files (read-only, never mutates .blend/.fbx):
      - Strips oversized tan wooden platters/crates/stone bases on small items
      - Re-keys Cycles lighting with deeper contrast and crisp specular rim light
      - Applies crisp, color-coded material overrides (cool blue-steel iron,
        saturated burnt-orange copper, rich dark walnut wood, lush emerald herbs,
        distinct ore rocks, vivid berries/nuts/slugs/crystals)
      - Auto-frames tight to ~92% fill and saves paired 512x512 + 256x256 PNGs

  Pass 2 (--pass2-grade):
    Global readability polish across all square manifest icons (excluding vanilla
    MercerSphere & Somersloop):
      - Adaptive midtone/gamma depth recovery for over-exposed/pale icons
      - Gentle S-curve contrast + vibrance boost (protects already-rich colors)
      - Subtle dark ambient silhouette rim/drop-shadow strictly inside safe bounds
        so icons pop cleanly off bright inventory slots with 0 edge clipping
      - Preserves 0.89-0.95 fill, cy=0.46, 0 edge clipping across all 512/256 pairs
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest.json"
sys.path.insert(0, str(REPO_ROOT / "tools"))

import normalize_icons as ni  # noqa: E402


# ---------------------------------------------------------------------------
# Pass 1 Specifications:
# Each entry maps manifest 512-icon stem -> source .blend + strip rules +
# per-material vibrant color overrides (base_rgb, metallic, roughness, emission_rgb, emission_strength)
# ---------------------------------------------------------------------------
def _mat(
    rgb: tuple[float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.45,
    emit_rgb: tuple[float, float, float] | None = None,
    emit_strength: float = 0.0,
) -> dict[str, Any]:
    return {
        "rgb": rgb,
        "metallic": metallic,
        "roughness": roughness,
        "emit_rgb": emit_rgb,
        "emit_strength": emit_strength,
    }


IRON_DARK = _mat((0.26, 0.33, 0.43), metallic=0.88, roughness=0.32)
IRON_STEEL = _mat((0.56, 0.66, 0.78), metallic=0.94, roughness=0.22)
IRON_BRIGHT = _mat((0.70, 0.78, 0.90), metallic=0.95, roughness=0.18)
COPPER_RICH = _mat((0.90, 0.32, 0.09), metallic=0.94, roughness=0.22)
COPPER_BRIGHT = _mat((0.98, 0.44, 0.15), metallic=0.94, roughness=0.18)
COPPER_DARK = _mat((0.56, 0.18, 0.05), metallic=0.88, roughness=0.32)
BRASS_RICH = _mat((0.94, 0.69, 0.15), metallic=0.93, roughness=0.22)
GOLD_ROYAL = _mat((1.00, 0.80, 0.12), metallic=0.96, roughness=0.18)
BRONZE_ACCENT = _mat((0.46, 0.30, 0.10), metallic=0.88, roughness=0.32)
WALNUT_DARK = _mat((0.20, 0.095, 0.042), metallic=0.0, roughness=0.55)
WALNUT_MID = _mat((0.32, 0.16, 0.068), metallic=0.0, roughness=0.50)
LEATHER_DARK = _mat((0.15, 0.08, 0.045), metallic=0.0, roughness=0.52)
SLATE_DARK = _mat((0.12, 0.13, 0.16), metallic=0.05, roughness=0.72)
SLATE_ASHLAR = _mat((0.36, 0.41, 0.48), metallic=0.0, roughness=0.68)
LIMESTONE_COOL = _mat((0.54, 0.58, 0.64), metallic=0.0, roughness=0.72)
HERB_EMERALD = _mat((0.08, 0.38, 0.11), metallic=0.0, roughness=0.58)
HERB_BRIGHT = _mat((0.15, 0.52, 0.15), metallic=0.0, roughness=0.52)
MALACHITE_TEAL = _mat((0.05, 0.32, 0.24), metallic=0.08, roughness=0.58)
HEMATITE_ROCK = _mat((0.16, 0.11, 0.10), metallic=0.18, roughness=0.68)
HEMATITE_RUST = _mat((0.52, 0.18, 0.08), metallic=0.45, roughness=0.46)
QUARTZ_MATRIX = _mat((0.16, 0.11, 0.22), metallic=0.05, roughness=0.66)
QUARTZ_ROSE = _mat((0.94, 0.38, 0.72), metallic=0.05, roughness=0.14, emit_rgb=(0.98, 0.32, 0.72), emit_strength=0.9)
QUARTZ_ROSE_GLOW = _mat((0.98, 0.45, 0.80), metallic=0.0, roughness=0.10, emit_rgb=(1.0, 0.35, 0.78), emit_strength=2.2)
CYAN_GLOW = _mat((0.04, 0.78, 1.0), metallic=0.0, roughness=0.12, emit_rgb=(0.04, 0.82, 1.0), emit_strength=3.2)
YELLOW_GLOW = _mat((1.0, 0.76, 0.04), metallic=0.0, roughness=0.12, emit_rgb=(1.0, 0.74, 0.04), emit_strength=3.0)
PURPLE_GLOW = _mat((0.68, 0.10, 1.0), metallic=0.0, roughness=0.12, emit_rgb=(0.74, 0.12, 1.0), emit_strength=3.4)
EMERALD_GLOW = _mat((0.08, 0.85, 0.38), metallic=0.0, roughness=0.18, emit_rgb=(0.08, 0.88, 0.38), emit_strength=2.2)
EMBER_GLOW = _mat((1.0, 0.32, 0.03), metallic=0.0, roughness=0.15, emit_rgb=(1.0, 0.32, 0.03), emit_strength=3.0)
RUBY_BERRY = _mat((0.86, 0.06, 0.18), metallic=0.0, roughness=0.18, emit_rgb=(0.75, 0.04, 0.14), emit_strength=0.35)
IVORY_BONE = _mat((0.76, 0.71, 0.62), metallic=0.0, roughness=0.46)
SNOW_SILICA = _mat((0.84, 0.91, 0.98), metallic=0.0, roughness=0.35, emit_rgb=(0.72, 0.88, 1.0), emit_strength=0.22)

# Spec fields:
#   blend: path relative to REPO_ROOT
#   strip_mats: list of material names whose faces are deleted from icon render
#   strip_mats_below_z: (mat_names, z_max) -> delete faces of those mats whose centroid Z < z_max
#   mats: dict[mat_name -> _mat(...)]
#   cam_dir: optional (x, y, z) normalized viewing direction override (default nice 3/4 hero angle)
HERO_ICON_SPECS: dict[str, dict[str, Any]] = {
    # --- Organics, Berries, Nuts, Mushrooms (strip giant platters/bases!) ---
    "T_Icon_Paleberry_512": {
        "blend": "assets/blender/mam/items/SM_FF_Paleberry.blend",
        "strip_mats": ["M_FF_WarmOak", "M_FF_Brass"],
        "mats": {
            "MI_FF_RubyBerryGlow": RUBY_BERRY,
            "M_FF_PatinaCopper": HERB_EMERALD,
        },
        "cam_dir": (0.85, -1.0, 0.80),
    },
    "T_Icon_BerylNut_512": {
        "blend": "assets/blender/mam/items/SM_FF_BerylNut.blend",
        "strip_mats_below_z": (["M_FF_Mahogany", "M_FF_Brass"], 0.042),
        "mats": {
            "M_FF_Mahogany": _mat((0.28, 0.10, 0.04), metallic=0.0, roughness=0.30),
            "MI_FF_EmeraldRuneGlow": _mat((0.12, 0.72, 0.42), metallic=0.0, roughness=0.22, emit_rgb=(0.10, 0.68, 0.38), emit_strength=0.65),
            "M_FF_Brass": BRONZE_ACCENT,
        },
        "cam_dir": (0.85, -1.0, 0.80),
    },
    "T_Icon_BaconAgaric_512": {
        "blend": "assets/blender/mam/items/SM_FF_BaconAgaric.blend",
        "strip_mats": ["M_FF_RoughStone"],
        "mats": {
            "M_FF_Mahogany": _mat((0.72, 0.10, 0.07), metallic=0.0, roughness=0.34),
            "M_FF_SailCanvas": _mat((0.80, 0.74, 0.62), metallic=0.0, roughness=0.52),
        },
        "cam_dir": (0.90, -1.0, 0.55),
    },
    "T_Icon_Mycelia_512": {
        "blend": "assets/blender/mam/items/SM_FF_Mycelia.blend",
        "strip_mats": ["M_FF_WarmOak"],
        "mats": {
            "M_FF_SailCanvas": _mat((0.46, 0.20, 0.82), metallic=0.0, roughness=0.35, emit_rgb=(0.38, 0.14, 0.78), emit_strength=0.45),
            "M_FF_PatinaCopper": _mat((0.08, 0.66, 0.58), metallic=0.0, roughness=0.32, emit_rgb=(0.06, 0.62, 0.54), emit_strength=0.55),
            "M_FF_Leather": _mat((0.22, 0.12, 0.32), metallic=0.0, roughness=0.50),
        },
        "cam_dir": (0.85, -1.0, 0.72),
    },
    # --- Power Slugs & Power Shard (strip giant platters!) ---
    "T_Icon_PowerSlug_Blue_512": {
        "blend": "assets/blender/mam/items/SM_FF_PowerSlug_Blue.blend",
        "strip_mats": ["M_FF_WarmOak", "M_FF_Brass"],
        "mats": {
            "M_FF_PatinaCopper": _mat((0.04, 0.36, 0.62), metallic=0.05, roughness=0.24, emit_rgb=(0.04, 0.45, 0.85), emit_strength=0.6),
            "MI_FF_ArcaneCyanGlow": CYAN_GLOW,
        },
        "cam_dir": (0.85, -1.0, 0.68),
    },
    "T_Icon_PowerSlug_Yellow_512": {
        "blend": "assets/blender/mam/items/SM_FF_PowerSlug_Yellow.blend",
        "strip_mats": ["M_FF_WarmOak", "M_FF_Brass"],
        "mats": {
            "M_FF_Brimstone": _mat((0.78, 0.44, 0.03), metallic=0.05, roughness=0.26, emit_rgb=(0.85, 0.48, 0.03), emit_strength=0.55),
            "MI_FF_SunGoldGlow": YELLOW_GLOW,
        },
        "cam_dir": (0.85, -1.0, 0.68),
    },
    "T_Icon_PowerSlug_Purple_512": {
        "blend": "assets/blender/mam/items/SM_FF_PowerSlug_Purple.blend",
        "strip_mats": ["M_FF_WarmOak", "M_FF_Brass"],
        "mats": {
            "M_FF_DarkBasalt": _mat((0.26, 0.06, 0.44), metallic=0.08, roughness=0.28, emit_rgb=(0.32, 0.06, 0.55), emit_strength=0.55),
            "MI_FF_AstralVioletGlow": PURPLE_GLOW,
        },
        "cam_dir": (0.85, -1.0, 0.68),
    },
    "T_Icon_PowerShard_512": {
        "blend": "assets/blender/mam/items/SM_FF_PowerShard.blend",
        "mats": {
            "MI_FF_ArcaneCyanGlow": CYAN_GLOW,
            "M_FF_SunGold": _mat((0.68, 0.48, 0.10), metallic=0.92, roughness=0.24),
            "M_FF_Brass": IRON_DARK,
        },
        "cam_dir": (0.82, -1.0, 0.48),
    },
    # --- Alien Remains (strip giant platters & bottom mounting strap!) ---
    "T_Icon_HogRemains_512": {
        "blend": "assets/blender/mam/items/SM_FF_HogRemains.blend",
        "strip_mats": ["M_FF_WarmOak", "M_FF_Brass"],
        "strip_mats_below_z": (["M_FF_WroughtIron"], 0.048),
        "mats": {
            "M_FF_Leather": _mat((0.36, 0.17, 0.09), metallic=0.0, roughness=0.45),
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_SailCanvas": IVORY_BONE,
        },
        "cam_dir": (0.85, -1.0, 0.60),
    },
    "T_Icon_SpitterRemains_512": {
        "blend": "assets/blender/mam/items/SM_FF_SpitterRemains.blend",
        "strip_mats": ["M_FF_WarmOak"],
        "strip_mats_below_z": (["M_FF_WroughtIron", "M_FF_Brass"], 0.048),
        "mats": {
            "M_FF_DarkBasalt": _mat((0.18, 0.15, 0.18), metallic=0.12, roughness=0.40),
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_Brass": GOLD_ROYAL,
            "M_FF_EmberGlow": EMBER_GLOW,
        },
        "cam_dir": (0.85, -1.0, 0.60),
    },
    "T_Icon_StingerRemains_512": {
        "blend": "assets/blender/mam/items/SM_FF_StingerRemains.blend",
        "strip_mats": ["M_FF_WarmOak", "M_FF_Brass"],
        "strip_mats_below_z": (["M_FF_WroughtIron"], 0.048),
        "mats": {
            "M_FF_DarkBasalt": _mat((0.10, 0.18, 0.14), metallic=0.22, roughness=0.30),
            "M_FF_WroughtIron": IRON_DARK,
            "MI_FF_EmeraldRuneGlow": EMERALD_GLOW,
        },
        "cam_dir": (0.85, -1.0, 0.60),
    },
    "T_Icon_HatcherRemains_512": {
        "blend": "assets/blender/mam/items/SM_FF_HatcherRemains.blend",
        "strip_mats": ["M_FF_WarmOak", "M_FF_Brass"],
        "strip_mats_below_z": (["M_FF_WroughtIron"], 0.048),
        "mats": {
            "M_FF_Leather": _mat((0.30, 0.12, 0.34), metallic=0.05, roughness=0.40),
            "M_FF_WroughtIron": IRON_DARK,
            "MI_FF_AstralVioletGlow": PURPLE_GLOW,
        },
        "cam_dir": (0.85, -1.0, 0.60),
    },
    # --- Iron Screws / Rivets & Silica (strip tan wooden box + corner posts!) ---
    "T_Icon_IronRivets_512": {
        "blend": "assets/blender/tier00/SM_FF_IronRivets.blend",
        "strip_mats": ["M_FF_WarmOak", "M_FF_Brass"],
        "strip_outer_xy": 0.145,
        "mats": {
            "M_FF_WroughtIron": IRON_STEEL,
            "M_FF_MithrilSteel": IRON_BRIGHT,
        },
        "cam_dir": (0.78, -1.0, 0.85),
    },
    "T_Icon_Silica_512": {
        "blend": "assets/blender/mam/items/SM_FF_Silica.blend",
        "mats": {
            "M_FF_WarmOak": IRON_DARK,
            "M_FF_WroughtIron": SLATE_DARK,
            "M_FF_Brass": IRON_STEEL,
            "M_FF_SailCanvas": SNOW_SILICA,
            "MI_FF_ArcaneCyanGlow": _mat((0.45, 0.88, 1.0), metallic=0.0, roughness=0.15, emit_rgb=(0.35, 0.85, 1.0), emit_strength=1.5),
        },
        "cam_dir": (0.85, -1.0, 0.72),
    },
    # --- Raw Ores & Quartz (distinct rock & mineral color-coding!) ---
    "T_Icon_BogIronOre_512": {
        "blend": "assets/blender/tier00/SM_FF_BogIronOre.blend",
        "mats": {
            "M_FF_RoughStone": HEMATITE_ROCK,
            "M_FF_WroughtIron": IRON_STEEL,
            "M_FF_MithrilSteel": IRON_BRIGHT,
            "M_FF_Copper": HEMATITE_RUST,
        },
    },
    "T_Icon_MalachiteCopperOre_512": {
        "blend": "assets/blender/tier00/SM_FF_MalachiteCopperOre.blend",
        "mats": {
            "M_FF_RoughStone": MALACHITE_TEAL,
            "M_FF_Copper": COPPER_RICH,
            "M_FF_Brass": COPPER_BRIGHT,
        },
    },
    "T_Icon_RoughFieldstone_512": {
        "blend": "assets/blender/tier00/SM_FF_RoughFieldstone.blend",
        "mats": {
            "M_FF_RoughStone": LIMESTONE_COOL,
            "M_FF_WroughtIron": SLATE_ASHLAR,
        },
    },
    "T_Icon_SunGoldOre_512": {
        "blend": "assets/blender/tier04/items/SM_FF_SunGoldOre.blend",
        "mats": {
            "M_FF_RoughStone": SLATE_DARK,
            "M_FF_DarkBasalt": SLATE_DARK,
            "M_FF_SunGold": GOLD_ROYAL,
            "M_FF_Brass": GOLD_ROYAL,
            "MI_FF_SunGoldGlow": _mat((1.0, 0.78, 0.12), metallic=0.9, roughness=0.16, emit_rgb=(1.0, 0.72, 0.08), emit_strength=1.0),
        },
    },
    "T_Icon_BrimstoneOre_512": {
        "blend": "assets/blender/tier04/items/SM_FF_BrimstoneOre.blend",
        "mats": {
            "M_FF_RoughStone": SLATE_DARK,
            "M_FF_DarkBasalt": SLATE_DARK,
            "M_FF_Brimstone": _mat((0.96, 0.88, 0.06), metallic=0.0, roughness=0.28, emit_rgb=(0.95, 0.85, 0.04), emit_strength=0.65),
            "M_FF_Brass": _mat((0.88, 0.76, 0.08), metallic=0.2, roughness=0.35),
        },
    },
    "T_Icon_RawQuartz_512": {
        "blend": "assets/blender/mam/items/SM_FF_RawQuartz.blend",
        "mats": {
            "M_FF_RoughStone": QUARTZ_MATRIX,
            "M_FF_QuartzCrystal": QUARTZ_ROSE,
            "M_FF_MithrilSteel": _mat((0.88, 0.56, 0.82), metallic=0.15, roughness=0.18),
            "MI_FF_ArcaneCyanGlow": QUARTZ_ROSE_GLOW,
        },
    },
    "T_Icon_QuartzCrystal_512": {
        "blend": "assets/blender/mam/items/SM_FF_QuartzCrystal.blend",
        "mats": {
            "M_FF_Brass": IRON_DARK,
            "M_FF_SunGold": BRONZE_ACCENT,
            "M_FF_QuartzCrystal": QUARTZ_ROSE,
            "MI_FF_ArcaneCyanGlow": QUARTZ_ROSE_GLOW,
            "M_FF_MithrilSteel": _mat((0.94, 0.62, 0.88), metallic=0.2, roughness=0.15),
        },
    },
    # --- Leaves, Biomass, Timber, Stone (vibrant green herbs, deep walnut wood, cool ashlar stone) ---
    "T_Icon_BrushwoodHerbs_512": {
        "blend": "assets/blender/tier00/SM_FF_BrushwoodHerbs.blend",
        "mats": {
            "M_FF_TimberPlanks": HERB_EMERALD,
            "M_FF_WarmOak": HERB_BRIGHT,
            "M_FF_Copper": _mat((0.18, 0.46, 0.14), metallic=0.0, roughness=0.54),
            "M_FF_Leather": WALNUT_DARK,
            "M_FF_Brass": BRONZE_ACCENT,
        },
    },
    "T_Icon_MulchedBiomass_512": {
        "blend": "assets/blender/tier02/items/SM_FF_MulchedBiomass.blend",
        "mats": {
            "M_FF_SailCanvas": _mat((0.14, 0.38, 0.15), metallic=0.0, roughness=0.62),
            "M_FF_WarmOak": HERB_BRIGHT,
            "M_FF_TimberPlanks": HERB_EMERALD,
            "M_FF_Leather": WALNUT_DARK,
            "M_FF_Brass": BRONZE_ACCENT,
        },
    },
    "T_Icon_PressedKindling_512": {
        "blend": "assets/blender/tier02/items/SM_FF_PressedKindling.blend",
        "mats": {
            "M_FF_TimberPlanks": _mat((0.18, 0.34, 0.10), metallic=0.0, roughness=0.58),
            "M_FF_WarmOak": WALNUT_MID,
            "M_FF_Leather": WALNUT_DARK,
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_Brass": BRONZE_ACCENT,
        },
    },
    "T_Icon_TimberLogs_512": {
        "blend": "assets/blender/tier00/SM_FF_TimberLogs.blend",
        "mats": {
            "M_FF_TimberPlanks": WALNUT_DARK,
            "M_FF_WarmOak": WALNUT_MID,
            "M_FF_Leather": LEATHER_DARK,
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_Copper": BRONZE_ACCENT,
        },
    },
    "T_Icon_TimberPlanks_512": {
        "blend": "assets/blender/tier00/SM_FF_TimberPlanks.blend",
        "mats": {
            "M_FF_TimberPlanks": _mat((0.36, 0.17, 0.065), metallic=0.0, roughness=0.48),
            "M_FF_WarmOak": _mat((0.26, 0.12, 0.048), metallic=0.0, roughness=0.52),
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_Brass": IRON_STEEL,
            "M_FF_Copper": BRONZE_ACCENT,
        },
    },
    "T_Icon_ReinforcedTimber_512": {
        "blend": "assets/blender/tier02/items/SM_FF_ReinforcedTimber.blend",
        "mats": {
            "M_FF_TimberPlanks": WALNUT_DARK,
            "M_FF_WarmOak": WALNUT_MID,
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_MithrilSteel": IRON_STEEL,
            "M_FF_Brass": BRONZE_ACCENT,
        },
    },
    "T_Icon_CutStone_512": {
        "blend": "assets/blender/tier00/SM_FF_CutStone.blend",
        "mats": {
            "M_FF_RoughStone": SLATE_ASHLAR,
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_MithrilSteel": IRON_STEEL,
            "M_FF_Brass": IRON_DARK,
        },
    },
    # --- Copper Family (saturated burnt reddish-copper, dark spool!) ---
    "T_Icon_CopperIngot_512": {
        "blend": "assets/blender/tier00/SM_FF_CopperIngot.blend",
        "mats": {
            "M_FF_Copper": COPPER_RICH,
            "M_FF_Brass": COPPER_BRIGHT,
            "M_FF_WroughtIron": COPPER_DARK,
        },
    },
    "T_Icon_CopperWire_512": {
        "blend": "assets/blender/tier00/SM_FF_CopperWire.blend",
        "mats": {
            "M_FF_WarmOak": WALNUT_DARK,
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_Brass": COPPER_BRIGHT,
            "M_FF_Copper": COPPER_RICH,
        },
    },
    "T_Icon_ConduitBraid_512": {
        "blend": "assets/blender/tier00/SM_FF_ConduitBraid.blend",
        "mats": {
            "M_FF_Leather": _mat((0.12, 0.08, 0.07), metallic=0.0, roughness=0.48),
            "M_FF_Copper": COPPER_RICH,
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_Brass": COPPER_BRIGHT,
        },
    },
    "T_Icon_CopperSheet_512": {
        "blend": "assets/blender/tier02/items/SM_FF_CopperSheet.blend",
        "mats": {
            "M_FF_Copper": COPPER_RICH,
            "M_FF_PatinaCopper": _mat((0.76, 0.24, 0.07), metallic=0.94, roughness=0.26),
            "M_FF_Brass": COPPER_BRIGHT,
            "M_FF_WroughtIron": COPPER_DARK,
        },
    },
    # --- Iron & Steel Family (crisp cool blue-steel gunmetal) ---
    "T_Icon_WroughtIronIngot_512": {
        "blend": "assets/blender/tier00/SM_FF_WroughtIronIngot.blend",
        "mats": {
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_MithrilSteel": IRON_STEEL,
            "M_FF_Brass": IRON_BRIGHT,
            "M_FF_Copper": IRON_DARK,
        },
    },
    "T_Icon_WroughtIronPlate_512": {
        "blend": "assets/blender/tier00/SM_FF_WroughtIronPlate.blend",
        "mats": {
            "M_FF_WroughtIron": IRON_STEEL,
            "M_FF_MithrilSteel": IRON_BRIGHT,
        },
        "cam_dir": (0.95, -1.05, 0.68),
    },
    "T_Icon_IronFittings_512": {
        "blend": "assets/blender/tier00/SM_FF_IronFittings.blend",
        "mats": {
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_MithrilSteel": IRON_BRIGHT,
            "M_FF_Brass": IRON_STEEL,
            "M_FF_Copper": IRON_DARK,
        },
    },
    "T_Icon_RivetedIronPlate_512": {
        "blend": "assets/blender/tier02/items/SM_FF_RivetedIronPlate.blend",
        "mats": {
            "M_FF_WroughtIron": _mat((0.11, 0.15, 0.22), metallic=0.88, roughness=0.34),
            "M_FF_MithrilSteel": _mat((0.30, 0.38, 0.49), metallic=0.92, roughness=0.26),
            "M_FF_Brass": BRASS_RICH,
        },
        "cam_dir": (0.62, -0.82, 1.15),
    },
    "T_Icon_CrucibleSteelIngot_512": {
        "blend": "assets/blender/tier03/items/SM_FF_CrucibleSteelIngot.blend",
        "mats": {
            "M_FF_WroughtIron": _mat((0.10, 0.14, 0.22), metallic=0.94, roughness=0.28),
            "M_FF_MithrilSteel": _mat((0.36, 0.48, 0.66), metallic=0.96, roughness=0.18),
            "M_FF_Brass": _mat((0.55, 0.68, 0.85), metallic=0.96, roughness=0.16),
        },
    },
    "T_Icon_SteelGirder_512": {
        "blend": "assets/blender/tier03/items/SM_FF_SteelGirder.blend",
        "mats": {
            "M_FF_WroughtIron": _mat((0.12, 0.16, 0.24), metallic=0.92, roughness=0.30),
            "M_FF_MithrilSteel": _mat((0.38, 0.50, 0.66), metallic=0.95, roughness=0.20),
            "M_FF_Brass": BRONZE_ACCENT,
        },
    },
    # --- Brass, Sun-Gold & Clockwork Family (rich royal gold vs dark iron) ---
    "T_Icon_BrassIngot_512": {
        "blend": "assets/blender/tier03/items/SM_FF_BrassIngot.blend",
        "mats": {
            "M_FF_Brass": BRASS_RICH,
            "M_FF_SunGold": GOLD_ROYAL,
            "M_FF_WroughtIron": IRON_DARK,
        },
    },
    "T_Icon_BoilerPlate_512": {
        "blend": "assets/blender/tier03/items/SM_FF_BoilerPlate.blend",
        "mats": {
            "M_FF_Brass": BRASS_RICH,
            "M_FF_Copper": COPPER_RICH,
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_MithrilSteel": IRON_STEEL,
        },
    },
    "T_Icon_BrassTubing_512": {
        "blend": "assets/blender/tier03/items/SM_FF_BrassTubing.blend",
        "mats": {
            "M_FF_Brass": BRASS_RICH,
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_Copper": BRONZE_ACCENT,
        },
    },
    "T_Icon_SunGoldIngot_512": {
        "blend": "assets/blender/tier04/items/SM_FF_SunGoldIngot.blend",
        "mats": {
            "M_FF_SunGold": GOLD_ROYAL,
            "M_FF_Brass": GOLD_ROYAL,
            "M_FF_WroughtIron": SLATE_DARK,
        },
    },
    "T_Icon_SunGoldWire_512": {
        "blend": "assets/blender/tier04/items/SM_FF_SunGoldWire.blend",
        "mats": {
            "M_FF_WarmOak": SLATE_DARK,
            "M_FF_WroughtIron": SLATE_DARK,
            "M_FF_SunGold": GOLD_ROYAL,
            "M_FF_Brass": GOLD_ROYAL,
        },
    },
    "T_Icon_ClockworkFraming_512": {
        "blend": "assets/blender/tier02/items/SM_FF_ClockworkFraming.blend",
        "mats": {
            "M_FF_Brass": BRASS_RICH,
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_Copper": COPPER_RICH,
            "M_FF_MithrilSteel": IRON_STEEL,
        },
    },
    "T_Icon_MainspringDrum_512": {
        "blend": "assets/blender/tier04/items/SM_FF_MainspringDrum.blend",
        "mats": {
            "M_FF_Brass": BRASS_RICH,
            "M_FF_WroughtIron": IRON_DARK,
            "M_FF_Copper": COPPER_RICH,
            "M_FF_MithrilSteel": IRON_STEEL,
        },
    },
    # --- Misc high-visibility inventory items ---
    "T_Icon_RunicLimiter_512": {
        "blend": "assets/blender/mam/items/SM_FF_RunicLimiter.blend",
        "mats": {
            "M_FF_DarkBasalt": _mat((0.06, 0.16, 0.14), metallic=0.15, roughness=0.36),
            "M_FF_Copper": COPPER_RICH,
            "M_FF_Brass": GOLD_ROYAL,
            "M_FF_SunGold": GOLD_ROYAL,
            "MI_FF_ArcaneCyanGlow": CYAN_GLOW,
        },
    },
    "T_Icon_GliderCanopy_512": {
        "blend": "assets/blender/mam/equipment/SM_FF_GliderCanopy_Item.blend",
        "mats": {
            "M_FF_SailCanvas": _mat((0.72, 0.14, 0.16), metallic=0.0, roughness=0.52),
            "M_FF_WarmOak": WALNUT_DARK,
            "M_FF_Leather": LEATHER_DARK,
            "M_FF_Brass": BRASS_RICH,
            "M_FF_WroughtIron": IRON_DARK,
        },
    },
    "T_Icon_GuildWrit_512": {
        "blend": "assets/blender/tier02/items/SM_FF_GuildWrit.blend",
        "mats": {
            "M_FF_SailCanvas": _mat((0.78, 0.66, 0.44), metallic=0.0, roughness=0.58),
            "M_FF_Copper": _mat((0.72, 0.08, 0.08), metallic=0.0, roughness=0.30),
            "M_FF_Brass": GOLD_ROYAL,
            "M_FF_WarmOak": WALNUT_DARK,
            "M_FF_Leather": _mat((0.62, 0.06, 0.08), metallic=0.0, roughness=0.35),
        },
    },
}


# ---------------------------------------------------------------------------
# Pass 1: Blender Cycles Hero Re-Render
# ---------------------------------------------------------------------------
def _apply_material_override(mat: Any, spec: dict[str, Any]) -> None:
    """
    Tint/re-key Blender material in-memory while preserving any existing Normal/Bump
    detail AND subtle PBR texture grain so wood/stone/metal never look flat plastic.
    """
    nt = mat.node_tree
    if nt is None:
        return
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return

    r, g, b = spec["rgb"]
    # Preserve existing Base Color texture luminance variation via a Multiply/Mix tint if linked!
    bc_inp = bsdf.inputs["Base Color"]
    if bc_inp.is_linked:
        src_sock = bc_inp.links[0].from_socket
        for l in list(bc_inp.links):
            nt.links.remove(l)
        # Convert original texture to grayscale luminance (detail variation ~0.7..1.25), then multiply by target color
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.clamp = True
        map_r.inputs["From Min"].default_value = 0.05
        map_r.inputs["From Max"].default_value = 0.90
        map_r.inputs["To Min"].default_value = 0.62
        map_r.inputs["To Max"].default_value = 1.24
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[6].default_value = (r, g, b, 1.0)
        nt.links.new(src_sock, bw.inputs["Color"])
        nt.links.new(bw.outputs["Val"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], mix.inputs[7])
        nt.links.new(mix.outputs[2], bc_inp)
    else:
        bc_inp.default_value = (r, g, b, 1.0)

    # Set crisp metallic & roughness (unlink flat/pale maps if needed while keeping normal map intact!)
    for inp_name, val in (("Metallic", float(spec["metallic"])), ("Roughness", float(spec["roughness"]))):
        inp = bsdf.inputs.get(inp_name)
        if inp is not None:
            for l in list(inp.links):
                nt.links.remove(l)
            inp.default_value = val

    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65

    if "Emission Color" in bsdf.inputs:
        for l in list(bsdf.inputs["Emission Color"].links):
            nt.links.remove(l)
        for l in list(bsdf.inputs["Emission Strength"].links):
            nt.links.remove(l)
        if spec.get("emit_rgb") and spec.get("emit_strength", 0.0) > 0.0:
            er, eg, eb = spec["emit_rgb"]
            bsdf.inputs["Emission Color"].default_value = (er, eg, eb, 1.0)
            bsdf.inputs["Emission Strength"].default_value = float(spec["emit_strength"])
        else:
            bsdf.inputs["Emission Strength"].default_value = 0.0


def _strip_platter_faces(
    obj: Any,
    strip_mats: list[str],
    strip_below_z: tuple[list[str], float] | None,
    strip_outer_xy: float | None = None,
) -> None:
    """Delete oversized platter/tray/base/corner-post faces in-memory before icon framing."""
    import bmesh

    mesh = obj.data
    mat_names = [m.name if m else "" for m in mesh.materials]
    strip_all_idx = {i for i, n in enumerate(mat_names) if n in strip_mats}
    strip_z_idx: set[int] = set()
    z_thresh = -1e9
    if strip_below_z:
        z_names, z_thresh = strip_below_z
        strip_z_idx = {i for i, n in enumerate(mat_names) if n in z_names}
    if not strip_all_idx and not strip_z_idx and strip_outer_xy is None:
        return

    bm = bmesh.new()
    bm.from_mesh(mesh)
    mw = obj.matrix_world
    to_del = []
    for f in bm.faces:
        wc = mw @ f.calc_center_median()
        if f.material_index in strip_all_idx:
            to_del.append(f)
        elif f.material_index in strip_z_idx and wc.z < z_thresh:
            to_del.append(f)
        elif strip_outer_xy is not None and (abs(wc.x) > strip_outer_xy or abs(wc.y) > strip_outer_xy):
            to_del.append(f)
    if to_del and len(to_del) < len(bm.faces):
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
        bm.to_mesh(mesh)
        mesh.update()
    bm.free()


def run_pass1_blender(icon_manifest_map: dict[str, tuple[Path, Path]], only: set[str] | None = None) -> int:
    import bpy
    from mathutils import Vector

    rendered = 0
    with tempfile.TemporaryDirectory(prefix="ff_icon_hero_") as tmpdir:
        tmp_png = Path(tmpdir) / "raw.png"
        for icon_name, spec in HERO_ICON_SPECS.items():
            if only and icon_name not in only and icon_name.replace("T_Icon_", "").replace("_512", "") not in only:
                continue
            if icon_name not in icon_manifest_map:
                print(f"[SKIP] {icon_name} not in manifest")
                continue
            blend_path = REPO_ROOT / spec["blend"]
            if not blend_path.exists():
                print(f"[WARN] Missing blend {blend_path} for {icon_name}")
                continue
            out_512, out_256 = icon_manifest_map[icon_name]

            bpy.ops.wm.open_mainfile(filepath=str(blend_path))
            scene = bpy.context.scene

            export_col = bpy.data.collections.get("Export_Model")
            if export_col:
                mesh_objs = [o for o in export_col.objects if o.type == "MESH" and not o.name.startswith("UCX_")]
                # Hide everything outside Export_Model (reference meshes, studio floors, etc.)
                for o in bpy.data.objects:
                    if o.type == "MESH" and o not in mesh_objs:
                        o.hide_render = True
                        o.hide_viewport = True
            else:
                mesh_objs = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("UCX_")]

            for o in mesh_objs:
                o.hide_render = False
                _strip_platter_faces(
                    o,
                    spec.get("strip_mats", []),
                    spec.get("strip_mats_below_z"),
                    spec.get("strip_outer_xy"),
                )

            # Apply crisp color-coded material overrides in-memory
            mat_overrides = spec.get("mats", {})
            for m in bpy.data.materials:
                if m.name in mat_overrides:
                    _apply_material_override(m, mat_overrides[m.name])
                else:
                    # Also check stripped .001 suffix
                    base_m = m.name.split(".")[0]
                    if base_m in mat_overrides:
                        _apply_material_override(m, mat_overrides[base_m])

            bpy.context.view_layer.update()
            # Recompute tight world-space bounding box of surviving mesh vertices
            pts = []
            for o in mesh_objs:
                mw = o.matrix_world
                for v in o.data.vertices:
                    pts.append(mw @ v.co)
            if not pts:
                print(f"[WARN] No vertices left in {icon_name}, skipping")
                continue

            min_v = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            max_v = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            center = (min_v + max_v) * 0.5
            extent = max_v - min_v
            radius = max(extent.length * 0.5, 0.05)

            # Remove existing lights & build rich high-contrast studio 3-point rig
            for o in list(bpy.data.objects):
                if o.type == "LIGHT":
                    bpy.data.objects.remove(o, do_unlink=True)

            # Balanced studio world (rich specular reflections on blue-steel/copper/gold without washing out midtones)
            world = scene.world or bpy.data.worlds.new("IconWorld")
            scene.world = world
            wnt = world.node_tree
            wnt.nodes.clear()
            wout = wnt.nodes.new("ShaderNodeOutputWorld")
            wbg = wnt.nodes.new("ShaderNodeBackground")
            wbg.inputs["Color"].default_value = (0.24, 0.27, 0.33, 1.0)
            wbg.inputs["Strength"].default_value = 0.90
            wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

            def _add_area(name: str, offset: Vector, energy: float, size: float, color: tuple[float, float, float]) -> None:
                ld = bpy.data.lights.new(name=name, type="AREA")
                ld.energy = energy * (radius * radius)
                ld.size = size * radius
                ld.color = color
                lo = bpy.data.objects.new(name, ld)
                scene.collection.objects.link(lo)
                lo.location = center + offset * radius
                direction = (center - lo.location).normalized()
                lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

            # Key (warm crisp front-right-top), soft cool fill, overhead metallic sheen softbox, punchy rim
            _add_area("Key", Vector((2.6, -2.8, 3.2)), energy=125.0, size=1.6, color=(1.0, 0.97, 0.92))
            _add_area("Fill", Vector((-3.2, -1.6, 1.6)), energy=38.0, size=2.4, color=(0.80, 0.89, 1.0))
            _add_area("TopSheen", Vector((0.3, -0.5, 4.0)), energy=55.0, size=2.6, color=(0.96, 0.98, 1.0))
            _add_area("Rim", Vector((-1.4, 3.0, 2.8)), energy=95.0, size=1.4, color=(1.0, 0.98, 0.94))

            # Camera auto-framed cleanly around surviving hero geometry
            cam_obj = scene.camera
            if cam_obj is None:
                cd = bpy.data.cameras.new("IconCam")
                cam_obj = bpy.data.objects.new("IconCam", cd)
                scene.collection.objects.link(cam_obj)
                scene.camera = cam_obj
            cam_obj.data.type = "PERSP"
            cam_obj.data.lens = 55.0
            cam_obj.data.clip_start = 0.005
            cam_obj.data.clip_end = 500.0
            cdir = Vector(spec.get("cam_dir", (0.85, -1.0, 0.65))).normalized()
            dist = radius * 3.15
            cam_obj.location = center + cdir * dist
            cam_obj.rotation_euler = (center - cam_obj.location).normalized().to_track_quat("-Z", "Y").to_euler()

            # Cycles GPU/CPU render settings (AgX Punchy / Medium High Contrast, transparent alpha)
            scene.render.engine = "CYCLES"
            try:
                prefs = bpy.context.preferences.addons["cycles"].preferences
                prefs.compute_device_type = "CUDA"
                prefs.get_devices()
                has_gpu = False
                for d in prefs.devices:
                    if d.type in ("CUDA", "OPTIX"):
                        d.use = True
                        has_gpu = True
                scene.cycles.device = "GPU" if has_gpu else "CPU"
            except Exception:
                scene.cycles.device = "CPU"
            scene.cycles.samples = 48
            scene.cycles.use_denoising = True
            scene.render.film_transparent = True
            scene.render.resolution_x = 640
            scene.render.resolution_y = 640
            scene.render.resolution_percentage = 100
            scene.render.image_settings.file_format = "PNG"
            scene.render.image_settings.color_mode = "RGBA"
            scene.view_settings.view_transform = "AgX"
            try:
                scene.view_settings.look = "AgX - Medium High Contrast"
            except Exception:
                pass
            scene.view_settings.exposure = -0.15
            scene.render.filepath = str(tmp_png)

            bpy.ops.render.render(write_still=True)
            ni.normalize_icon_pair(tmp_png, out_512, out_256, target_fill=0.92, optical_cy=0.46)
            rendered += 1
            print(f"[PASS1] Rendered {icon_name} -> {out_512.relative_to(REPO_ROOT)}")

    return rendered


# ---------------------------------------------------------------------------
# Pass 2: Global Readability Grade + Crisp Silhouette Rim across ALL icons
# ---------------------------------------------------------------------------
def grade_icon_image(
    im: Image.Image,
    already_rerendered: bool = False,
) -> Image.Image:
    """
    Enhance visual readability on Satisfactory's light-grey inventory slot:
      - Adaptive midtone depth recovery for pale/over-exposed icons
      - Gentle S-curve contrast + selective vibrance (lifts dull tan/pastel colors)
      - Subtle crisp dark ambient silhouette drop-shadow strictly inside alpha bounds
    """
    rgba = im.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.float32) / 255.0
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    mask = alpha > 0.15
    if not np.any(mask):
        return rgba

    # Measure mean luminance on solid pixels
    lum = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
    mean_lum = float(np.mean(lum[mask]))

    # 1. Adaptive gamma / exposure pull-down for washed-out pale icons
    if already_rerendered:
        gamma = 1.06 if mean_lum > 0.50 else 1.00
        contrast = 1.08
        vibrance = 0.14
    else:
        if mean_lum > 0.62:
            gamma = 1.32
        elif mean_lum > 0.54:
            gamma = 1.24
        elif mean_lum > 0.46:
            gamma = 1.15
        elif mean_lum > 0.36:
            gamma = 1.07
        else:
            gamma = 1.00
        contrast = 1.15
        vibrance = 0.24

    out_rgb = np.power(np.clip(rgb, 0.0, 1.0), gamma)

    # 2. Gentle S-curve contrast around mid-pivot 0.44
    pivot = 0.44
    out_rgb = np.clip((out_rgb - pivot) * contrast + pivot, 0.0, 1.0)

    # 3. Selective vibrance boost (boosts washed-out colors more than already-vivid ones)
    c_max = np.max(out_rgb, axis=2, keepdims=True)
    c_min = np.min(out_rgb, axis=2, keepdims=True)
    sat = (c_max - c_min) / np.maximum(c_max, 1e-4)
    gray = (0.2126 * out_rgb[:, :, 0:1] + 0.7152 * out_rgb[:, :, 1:2] + 0.0722 * out_rgb[:, :, 2:3])
    boost = 1.0 + vibrance * (1.0 - sat * 0.75)
    out_rgb = np.clip(gray + (out_rgb - gray) * boost, 0.0, 1.0)

    # 4. Crisp subtle interior edge darkening + tight dark ambient rim shadow
    #    Keep shadow radius small (2px on 512px) so bounding box stays strictly within 0.89-0.95 fill!
    h, w = alpha.shape
    a_u8 = np.clip(np.rint(alpha * 255.0), 0, 255).astype(np.uint8)
    a_im = Image.fromarray(a_u8, mode="L")

    # Tight outer ambient shadow (offset +1,+2 px, soft 2.2px blur) for crisp separation off bright grey UI slots
    # Guard: only composite shadow inside the safe 3.5% margin so edge_clipped stays 0!
    margin = max(2, int(round(w * 0.032)))
    safe_mask = np.zeros((h, w), dtype=np.float32)
    safe_mask[margin : h - margin, margin : w - margin] = 1.0

    blur_r = max(1.0, w * 0.0045)
    off_x = max(1, int(round(w * 0.0025)))
    off_y = max(1, int(round(h * 0.0045)))

    shifted = Image.new("L", (w, h), 0)
    shifted.paste(a_im, (off_x, off_y))
    shadow_a = np.asarray(shifted.filter(ImageFilter.GaussianBlur(radius=blur_r)), dtype=np.float32) / 255.0
    shadow_a *= 0.42 * safe_mask

    # Also add a crisp 1px dark rim right around the silhouette (radius 0.8px) for instant 64px readability
    rim_a = np.asarray(a_im.filter(ImageFilter.GaussianBlur(radius=max(0.8, w * 0.0022))), dtype=np.float32) / 255.0
    rim_a = np.clip(rim_a * 1.35, 0.0, 1.0) * 0.34 * safe_mask

    bg_a = np.clip(1.0 - (1.0 - shadow_a) * (1.0 - rim_a), 0.0, 1.0)
    bg_col = np.array([0.055, 0.045, 0.040], dtype=np.float32)[None, None, :]

    # Standard Porter-Duff "foreground OVER dark ambient shadow"
    comp_a = alpha + bg_a * (1.0 - alpha)
    comp_rgb = np.zeros_like(out_rgb)
    nz = comp_a > 1e-4
    comp_rgb[nz] = (
        out_rgb[nz] * alpha[nz, None] + bg_col[0, 0, :] * (bg_a[nz, None] * (1.0 - alpha[nz, None]))
    ) / comp_a[nz, None]

    out_u8 = np.dstack(
        [
            np.clip(np.rint(comp_rgb * 255.0), 0, 255).astype(np.uint8),
            np.clip(np.rint(comp_a * 255.0), 0, 255).astype(np.uint8),
        ]
    )
    return Image.fromarray(out_u8, mode="RGBA")


def run_pass2_grade(
    icon_pairs: list[tuple[str, Path, Path]],
    rerendered_names: set[str],
    skip_names: set[str],
) -> int:
    graded = 0
    for name, p512, p256 in icon_pairs:
        if name in skip_names or not p512.exists():
            continue
        with Image.open(p512) as im:
            graded_im = grade_icon_image(im, already_rerendered=(name in rerendered_names))
        ni.normalize_icon_pair(graded_im, p512, p256, target_fill=0.92, optical_cy=0.46, sharpen_on_upscale=False)
        graded += 1
    return graded


def render_contact_sheet(
    icon_pairs_map: dict[str, tuple[Path, Path]],
    names: list[str],
    out_path: Path,
    slot_bg: tuple[int, int, int] = (212, 212, 212),
) -> None:
    """Render a realistic Satisfactory light-grey inventory slot grid preview."""
    cols = 9
    cell = 96
    pad = 8
    rows = max(1, math.ceil(len(names) / cols))
    canvas = Image.new("RGB", (cols * (cell + pad) + pad, rows * (cell + pad) + pad), (34, 34, 38))
    draw = ImageDraw.Draw(canvas)
    for idx, name in enumerate(names):
        if name not in icon_pairs_map:
            continue
        p512, _ = icon_pairs_map[name]
        if not p512.exists():
            continue
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell + pad)
        y0 = pad + r * (cell + pad)
        draw.rectangle([x0, y0, x0 + cell - 1, y0 + cell - 1], fill=slot_bg, outline=(150, 150, 155))
        with Image.open(p512) as im:
            thumb = im.convert("RGBA").resize((cell - 10, cell - 10), Image.Resampling.LANCZOS)
        canvas.paste(thumb, (x0 + 5, y0 + 5), thumb)
    canvas.save(out_path, format="PNG")
    print(f"[QA] Saved inventory slot preview -> {out_path}")


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
        if "--" in argv:
            argv = argv[argv.index("--") + 1 :]
    parser = argparse.ArgumentParser(description="FantisFactory inventory icon readability overhaul.")
    parser.add_argument("--pass1-blender", action="store_true", help="Re-render hero items in headless Blender.")
    parser.add_argument("--pass2-grade", action="store_true", help="Grade all square manifest icons for slot readability.")
    parser.add_argument("--only", nargs="*", default=None, help="Optional subset of icon names for Pass 1.")
    parser.add_argument("--qa-out", type=Path, default=None, help="Output path for light-grey slot QA grid.")
    args = parser.parse_args(argv)

    pairs = ni._load_manifest_icon_pairs()
    pairs_map = {n: (p512, p256) for n, p512, p256 in pairs}
    skip_vanilla = {"T_Icon_MercerSphere_512", "T_Icon_Somersloop_512"}

    rerendered: set[str] = set()
    if args.pass1_blender:
        only_set = set(args.only) if args.only else None
        count = run_pass1_blender(pairs_map, only=only_set)
        rerendered = set(HERO_ICON_SPECS.keys()) if not only_set else {k for k in HERO_ICON_SPECS if k in only_set}
        print(f"[PASS1] Completed {count} Blender hero icon re-renders.")

    if args.pass2_grade:
        # Mark all HERO_ICON_SPECS as already re-rendered so they only get gentle finishing + crisp rim
        count = run_pass2_grade(pairs, rerendered_names=set(HERO_ICON_SPECS.keys()), skip_names=skip_vanilla)
        print(f"[PASS2] Graded and normalized {count} square manifest icon pairs.")

    if args.qa_out:
        render_contact_sheet(pairs_map, list(HERO_ICON_SPECS.keys()), args.qa_out)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
