#!/usr/bin/env python3
"""
Generate FantisFactory's opt-in High-Contrast UI icon set (T_Icon_HC_*)
and Sign/Blueprint/Elevator Monochrome icon set (T_Icon_Mono_*), plus
deterministic append-only icon_library_manifest.json and
ue_import_manifest_high_contrast_icons.json.

Usage:
  .venv/bin/python tools/generate_high_contrast_icons.py --generate --audit \
    --qa-hc /tmp/qa_icons_hc_compare.png --qa-mono /tmp/qa_icons_mono_grid.png
  .venv/bin/python tools/generate_high_contrast_icons.py --audit
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
BASE_MANIFEST_PATH = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest.json"
HC_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "ui_icons_hc"
MONO_EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "ui_icons_mono"
ICON_LIB_MANIFEST_PATH = REPO_ROOT / "assets" / "packs" / "manifests" / "icon_library_manifest.json"
HC_UE_MANIFEST_PATH = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest_high_contrast_icons.json"
TAPE_ICON_PATH = REPO_ROOT / "assets" / "icons" / "T_FF_Tape_Medieval_Icon.png"
BANNER_ICON_NAME = "T_Icon_Shop_GuildCrestBanner"

# Native C++ FantisFactory descriptors to register directly in FF_IconLibrary (IDs 2000+)
NATIVE_DESCRIPTORS: list[tuple[str, str, str, str]] = [
    (
        "/Script/FantisFactory.Desc_FF_WoodcuttersAxe",
        "ESIT_Equipment",
        "Woodcutter's Axe",
        "/FantisFactoryIcons/Tier00/Icons/T_Icon_WoodcuttersAxe_512.T_Icon_WoodcuttersAxe_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_TimberPlanks",
        "ESIT_Part",
        "Timber Planks",
        "/FantisFactoryIcons/Tier00/Icons/T_Icon_TimberPlanks_512.T_Icon_TimberPlanks_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Steam",
        "ESIT_Part",
        "High-Pressure Steam",
        "/FantisFactoryIcons/Tier03/Icons/T_Icon_HighPressureSteam_512.T_Icon_HighPressureSteam_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_SuperheatedSteam",
        "ESIT_Part",
        "Superheated Steam",
        "/FantisFactoryIcons/Tier06/Icons/T_Icon_SuperheatedSteam_512.T_Icon_SuperheatedSteam_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_BrassIngot",
        "ESIT_Part",
        "Brass Ingot",
        "/FantisFactoryIcons/Tier03/Icons/T_Icon_BrassIngot_512.T_Icon_BrassIngot_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_BoilerPlate",
        "ESIT_Part",
        "Boiler Plate",
        "/FantisFactoryIcons/Tier03/Icons/T_Icon_BoilerPlate_512.T_Icon_BoilerPlate_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_TimberWindmill",
        "ESIT_Building",
        "Timber Windmill",
        "/FantisFactoryIcons/Tier01/Icons/T_Icon_TimberWindmill_512.T_Icon_TimberWindmill_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_SteamBoiler",
        "ESIT_Building",
        "Firetube Steam Boiler",
        "/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamBoiler_512.T_Icon_SteamBoiler_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_SteamTurbine",
        "ESIT_Building",
        "Brass Steam Turbine",
        "/FantisFactoryIcons/Tier03/Icons/T_Icon_SteamTurbine_512.T_Icon_SteamTurbine_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_MasonryWindmill",
        "ESIT_Building",
        "Masonry Windmill",
        "/FantisFactoryIcons/Tier03/Icons/T_Icon_MasonryWindmill_512.T_Icon_MasonryWindmill_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_AetherWindSpire",
        "ESIT_Building",
        "Aether Wind Spire",
        "/FantisFactoryIcons/Tier06/Icons/T_Icon_AetherWindSpire_512.T_Icon_AetherWindSpire_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_MithrilBoiler",
        "ESIT_Building",
        "Mithril Steam Boiler",
        "/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilBoiler_512.T_Icon_MithrilBoiler_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_MithrilSteamTurbine",
        "ESIT_Building",
        "Mithril Compound Turbine",
        "/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilSteamTurbine_512.T_Icon_MithrilSteamTurbine_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_ArcaneBoiler",
        "ESIT_Building",
        "Arcane Aether-Core Boiler",
        "/FantisFactoryIcons/Tier07/Icons/T_Icon_ArcaneBoiler_512.T_Icon_ArcaneBoiler_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_AstralSteamDynamo",
        "ESIT_Building",
        "Astral Steam Dynamo",
        "/FantisFactoryIcons/Tier07/Icons/T_Icon_AstralSteamDynamo_512.T_Icon_AstralSteamDynamo_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Condensate",
        "ESIT_Part",
        "Warm Condensate",
        "/FantisFactoryIcons/Tier06/Icons/T_Icon_WarmCondensate_512.T_Icon_WarmCondensate_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_SteamSuperheater",
        "ESIT_Building",
        "Steam Superheater",
        "/FantisFactoryIcons/Tier04/Icons/T_Icon_SteamSuperheater_512.T_Icon_SteamSuperheater_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Desuperheater",
        "ESIT_Building",
        "Desuperheater Valve",
        "/FantisFactoryIcons/Tier04/Icons/T_Icon_Desuperheater_512.T_Icon_Desuperheater_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_AetherBoiler",
        "ESIT_Building",
        "Aether-Fired Boiler",
        "/FantisFactoryIcons/Tier05/Icons/T_Icon_AetherBoiler_512.T_Icon_AetherBoiler_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_CoolingTower",
        "ESIT_Building",
        "Condensing Cooling Tower",
        "/FantisFactoryIcons/Tier06/Icons/T_Icon_CoolingTower_512.T_Icon_CoolingTower_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_CondensingMithrilTurbine",
        "ESIT_Building",
        "Condensing Mithril Turbine",
        "/FantisFactoryIcons/Tier06/Icons/T_Icon_CondensingMithrilTurbine_512.T_Icon_CondensingMithrilTurbine_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_CondensingAstralDynamo",
        "ESIT_Building",
        "Condensing Astral Dynamo",
        "/FantisFactoryIcons/Tier07/Icons/T_Icon_CondensingAstralDynamo_512.T_Icon_CondensingAstralDynamo_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_WallTorch",
        "ESIT_Building",
        "Wrought-Iron Wall Torch",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_WallTorch_512.T_Icon_WallTorch_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_StandingBrazier",
        "ESIT_Building",
        "Standing Iron Brazier",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_StandingBrazier_512.T_Icon_StandingBrazier_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_ArrivalVesselDecor",
        "ESIT_Building",
        "Arrival Vessel Monument",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_ArrivalVesselMonument_512.T_Icon_ArrivalVesselMonument_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_HayBale",
        "ESIT_Building",
        "Thatched Straw Bale Stack",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_HayBale_512.T_Icon_Prop_HayBale_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_OakKegs",
        "ESIT_Building",
        "Guild Stillage & Oak Kegs",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_OakKegs_512.T_Icon_Prop_OakKegs_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_GuildBanner",
        "ESIT_Building",
        "Guild Heraldic Banner",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GuildBanner_512.T_Icon_Prop_GuildBanner_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_CrateStack",
        "ESIT_Building",
        "Supply Crates & Grain Sacks",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CrateStack_512.T_Icon_Prop_CrateStack_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_MedievalAutomaton",
        "ESIT_Equipment",
        "Ironclad Knight Automaton",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_MedievalAutomaton_512.T_Icon_MedievalAutomaton_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_AutomatonWaystation",
        "ESIT_Building",
        "Clockwork Automaton Waystation",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_AutomatonWaystation_512.T_Icon_AutomatonWaystation_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_AlchemicalCauldron",
        "ESIT_Building",
        "Bubbling Alchemical Cauldron",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_AlchemicalCauldron_512.T_Icon_Prop_AlchemicalCauldron_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_AnvilQuench",
        "ESIT_Building",
        "Blacksmith's Anvil & Quench Trough",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_AnvilQuench_512.T_Icon_Prop_AnvilQuench_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_ArcaneCrystalPlinth",
        "ESIT_Building",
        "Arcane Crystal Plinth",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_ArcaneCrystalPlinth_512.T_Icon_Prop_ArcaneCrystalPlinth_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_ArcheryTarget",
        "ESIT_Building",
        "Crossbow Archery Target",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_ArcheryTarget_512.T_Icon_Prop_ArcheryTarget_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_CelestialOrrery",
        "ESIT_Building",
        "Clockwork Celestial Orrery",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CelestialOrrery_512.T_Icon_Prop_CelestialOrrery_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_CoalBunker",
        "ESIT_Building",
        "Forge Coal Bunker & Shovel Stand",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CoalBunker_512.T_Icon_Prop_CoalBunker_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_CourtyardBench",
        "ESIT_Building",
        "Courtyard Oak Bench",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_CourtyardBench_512.T_Icon_Prop_CourtyardBench_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_DragonClawUrn",
        "ESIT_Building",
        "Dragon-Claw Ember Urn",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonClawUrn_512.T_Icon_Prop_DragonClawUrn_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_DragonHeadTrophy",
        "ESIT_Building",
        "Mounted Dragon Head Wall Trophy",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonHeadTrophy_512.T_Icon_Prop_DragonHeadTrophy_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_DragonSkullPedestal",
        "ESIT_Building",
        "Dragon Skull Pedestal Monument",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonSkullPedestal_512.T_Icon_Prop_DragonSkullPedestal_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_DragonTapestry",
        "ESIT_Building",
        "Heraldic Dragon Wall Tapestry",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_DragonTapestry_512.T_Icon_Prop_DragonTapestry_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_FirewoodRack",
        "ESIT_Building",
        "Covered Firewood & Timber Rack",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_FirewoodRack_512.T_Icon_Prop_FirewoodRack_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_GrimoireLectern",
        "ESIT_Building",
        "Scholar's Grimoire Lectern",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GrimoireLectern_512.T_Icon_Prop_GrimoireLectern_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_GuildNoticeBoard",
        "ESIT_Building",
        "Guild Notice Board",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GuildNoticeBoard_512.T_Icon_Prop_GuildNoticeBoard_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_GuildSignpost",
        "ESIT_Building",
        "Guild Directional Signpost",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_GuildSignpost_512.T_Icon_Prop_GuildSignpost_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_MarketStall",
        "ESIT_Building",
        "Market Provision Stall",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_MarketStall_512.T_Icon_Prop_MarketStall_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_OreStoneCart",
        "ESIT_Building",
        "Ore & Stone Handcart",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_OreStoneCart_512.T_Icon_Prop_OreStoneCart_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_PotionCabinet",
        "ESIT_Building",
        "Alchemist's Potion Cabinet",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_PotionCabinet_512.T_Icon_Prop_PotionCabinet_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_QuarryWinch",
        "ESIT_Building",
        "Quarry Winch & Stone Pallet",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_QuarryWinch_512.T_Icon_Prop_QuarryWinch_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_SentryBell",
        "ESIT_Building",
        "Guardhouse Sentry Bell",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_SentryBell_512.T_Icon_Prop_SentryBell_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_SkySpyglass",
        "ESIT_Building",
        "Sky-Hunter's Spyglass Stand",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_SkySpyglass_512.T_Icon_Prop_SkySpyglass_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_StoneWell",
        "ESIT_Building",
        "FantisFactory Stone Well",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_StoneWell_512.T_Icon_Prop_StoneWell_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_TrainingDummy",
        "ESIT_Building",
        "Workable Training Dummy",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_TrainingDummy_512.T_Icon_Prop_TrainingDummy_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_WallShield",
        "ESIT_Building",
        "Heraldic Wall Shield & Halberds",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_WallShield_512.T_Icon_Prop_WallShield_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_Prop_WeaponRack",
        "ESIT_Building",
        "Garrison Weapon & Shield Rack",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_Prop_WeaponRack_512.T_Icon_Prop_WeaponRack_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_WoodDrawbridge",
        "ESIT_Building",
        "Timber Moat Drawbridge",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_WoodDrawbridge_512.T_Icon_WoodDrawbridge_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_StoneDrawbridge",
        "ESIT_Building",
        "Fortress Stone Drawbridge",
        "/FantisFactoryIcons/Shop/Icons/T_Icon_StoneDrawbridge_512.T_Icon_StoneDrawbridge_512",
    ),
    (
        "/Script/FantisFactory.Desc_FF_RailDrawbridge",
        "ESIT_Building",
        "Grand Railway Bascule Drawbridge",
        "/FantisFactoryIcons/Tier06/Icons/T_Icon_RailDrawbridge_512.T_Icon_RailDrawbridge_512",
    ),
]


def _separable_edt(fg_mask: np.ndarray, max_radius: int) -> np.ndarray:
    """
    Compute exact Euclidean distance (in pixels) from every pixel to the nearest
    True pixel in `fg_mask`, capped at `max_radius + 1.0`.
    Runs via two 1D separable sweeps (vertical then horizontal).
    """
    h, w = fg_mask.shape
    inf_sq = float((max_radius + 2) ** 2 * 4)
    vert_sq = np.full((h, w), inf_sq, dtype=np.float32)

    for dy in range(-max_radius, max_radius + 1):
        dy_sq = float(dy * dy)
        if dy == 0:
            src = fg_mask
            dst = vert_sq
        elif dy > 0:
            # src shifted up (pixel at y looks at y + dy)
            src = fg_mask[dy:, :]
            dst = vert_sq[: h - dy, :]
        else:
            src = fg_mask[: h + dy, :]
            dst = vert_sq[-dy:, :]
        np.minimum(dst, np.where(src, dy_sq, inf_sq), out=dst)

    min_sq = np.full((h, w), inf_sq, dtype=np.float32)
    for dx in range(-max_radius, max_radius + 1):
        dx_sq = float(dx * dx)
        if dx == 0:
            src_v = vert_sq
            dst_m = min_sq
        elif dx > 0:
            src_v = vert_sq[:, dx:]
            dst_m = min_sq[:, : w - dx]
        else:
            src_v = vert_sq[:, : w + dx]
            dst_m = min_sq[:, -dx:]
        np.minimum(dst_m, src_v + dx_sq, out=dst_m)

    dist = np.sqrt(min_sq)
    return np.minimum(dist, float(max_radius + 1))


def _morph_dilate(mask_bool: np.ndarray, radius: int) -> np.ndarray:
    """Exact circular dilation using separable EDT."""
    if radius <= 0:
        return mask_bool
    return _separable_edt(mask_bool, radius) <= (float(radius) + 0.15)


def _morph_erode(mask_bool: np.ndarray, radius: int) -> np.ndarray:
    """Exact circular erosion using separable EDT on inverted mask."""
    if radius <= 0:
        return mask_bool
    return _separable_edt(~mask_bool, radius) > (float(radius) + 0.15)


def _reframe_premultiplied(
    src_rgba: Image.Image,
    out_sizes: tuple[int, ...],
    target_fill: float,
    optical_cy: float,
    margin_ratio: float,
    monochrome_pure_white: bool = False,
) -> dict[int, Image.Image]:
    """
    Crop to tight alpha bounds and scale with premultiplied LANCZOS into square
    output canvases matching normalize_icons.py conventions.
    """
    arr = np.asarray(src_rgba.convert("RGBA"), dtype=np.uint8)
    h, w = arr.shape[:2]
    alpha_u8 = arr[:, :, 3]
    ys, xs = np.where(alpha_u8 > 8)
    if len(xs) == 0:
        raise ValueError("Empty alpha mask while reframing icon.")

    tight_x0 = int(xs.min())
    tight_y0 = int(ys.min())
    tight_x1 = int(xs.max()) + 1
    tight_y1 = int(ys.max()) + 1
    tight_w = tight_x1 - tight_x0
    tight_h = tight_y1 - tight_y0

    crop_x0 = max(0, tight_x0 - 2)
    crop_y0 = max(0, tight_y0 - 2)
    crop_x1 = min(w, tight_x1 + 2)
    crop_y1 = min(h, tight_y1 + 2)
    crop_arr = arr[crop_y0:crop_y1, crop_x0:crop_x1].astype(np.float32)
    crop_h, crop_w = crop_arr.shape[:2]

    a_norm = crop_arr[:, :, 3:4] / 255.0
    premul_rgb = crop_arr[:, :, :3] * a_norm
    ch_r = Image.fromarray(premul_rgb[:, :, 0], mode="F")
    ch_g = Image.fromarray(premul_rgb[:, :, 1], mode="F")
    ch_b = Image.fromarray(premul_rgb[:, :, 2], mode="F")
    ch_a = Image.fromarray(crop_arr[:, :, 3], mode="F")

    pad_left = float(tight_x0 - crop_x0)
    pad_top = float(tight_y0 - crop_y0)

    outputs: dict[int, Image.Image] = {}
    for size_px in out_sizes:
        margin = round(size_px * margin_ratio)
        target_span = round(size_px * target_fill)
        scale = target_span / float(max(tight_w, tight_h))

        new_w = max(1, round(crop_w * scale))
        new_h = max(1, round(crop_h * scale))
        if max(new_w, new_h) > size_px - 2:
            scale = float(size_px - 2) / float(max(crop_w, crop_h))
            new_w = max(1, round(crop_w * scale))
            new_h = max(1, round(crop_h * scale))

        a_res = np.clip(np.asarray(ch_a.resize((new_w, new_h), Image.Resampling.LANCZOS), dtype=np.float32), 0.0, 255.0)
        if monochrome_pure_white:
            rgb_u8 = np.full((new_h, new_w, 3), 255, dtype=np.uint8)
        else:
            r_res = np.asarray(ch_r.resize((new_w, new_h), Image.Resampling.LANCZOS), dtype=np.float32)
            g_res = np.asarray(ch_g.resize((new_w, new_h), Image.Resampling.LANCZOS), dtype=np.float32)
            b_res = np.asarray(ch_b.resize((new_w, new_h), Image.Resampling.LANCZOS), dtype=np.float32)
            premul_res = np.stack([r_res, g_res, b_res], axis=2)
            mask = a_res > 0.5
            rgb_f = np.zeros((new_h, new_w, 3), dtype=np.float32)
            rgb_f[mask] = np.clip((premul_res[mask] * 255.0) / a_res[mask, None], 0.0, 255.0)
            rgb_u8 = np.clip(np.rint(rgb_f), 0, 255).astype(np.uint8)

        a_u8 = np.clip(np.rint(a_res), 0, 255).astype(np.uint8)
        resized_rgba = Image.fromarray(np.dstack([rgb_u8, a_u8]), mode="RGBA")

        new_tight_w = tight_w * scale
        new_tight_h = tight_h * scale
        placed_tight_x0 = round((size_px - new_tight_w) * 0.5)
        placed_tight_y0 = max(
            margin,
            min(size_px - margin - round(new_tight_h), round(size_px * optical_cy - new_tight_h * 0.5)),
        )
        paste_x = max(0, min(size_px - new_w, round(placed_tight_x0 - pad_left * scale)))
        paste_y = max(0, min(size_px - new_h, round(placed_tight_y0 - pad_top * scale)))

        canvas = Image.new("RGBA", (size_px, size_px), (0, 0, 0, 0))
        canvas.paste(resized_rgba, (paste_x, paste_y), resized_rgba)
        if monochrome_pure_white:
            # Ensure even transparent pixels carry pure-white RGB for bilinear UI filtering safety
            c_arr = np.asarray(canvas, dtype=np.uint8).copy()
            c_arr[:, :, :3] = 255
            canvas = Image.fromarray(c_arr, mode="RGBA")
        outputs[size_px] = canvas

    return outputs


def _enhance_rgb_high_contrast(arr_rgba: np.ndarray) -> np.ndarray:
    """
    Adaptive shadow/tonal lift, local clarity, and saturation boost for dark
    medieval/steampunk assets while preserving highlight rolloff on bright icons.
    Input: HxWx4 float32 in [0, 255]. Returns HxWx3 float32 in [0, 255].
    """
    rgb = np.clip(arr_rgba[:, :, :3] / 255.0, 0.0, 1.0)
    alpha = np.clip(arr_rgba[:, :, 3] / 255.0, 0.0, 1.0)
    fg = alpha > 0.12

    lum = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
    mean_lum = float(lum[fg].mean()) if fg.any() else 0.5

    # Smooth adaptive lift strength: strong for crushed iron/void-ash (mean ~0.24), mild for bright icons
    darkness = float(np.clip((0.56 - mean_lum) / 0.34, 0.0, 1.0))
    gamma = 1.0 - 0.36 * darkness  # down to 0.64 on very dark icons

    # Blend luminance-preserving lift + mild per-channel shadow lift so pure black still lifts cleanly
    lum_lifted = np.power(np.clip(lum, 1e-5, 1.0), gamma)
    lum_lifted = np.clip(lum_lifted + 0.045 * darkness * np.square(1.0 - lum_lifted), 0.0, 1.0)

    ratio = np.where(lum > 1e-4, lum_lifted / np.maximum(lum, 1e-4), 1.0)
    rgb_ratio = np.clip(rgb * ratio[:, :, None], 0.0, 1.0)
    rgb_gamma = np.clip(np.power(np.clip(rgb, 1e-5, 1.0), gamma) + 0.035 * darkness, 0.0, 1.0)
    rgb_lifted = 0.68 * rgb_ratio + 0.32 * rgb_gamma

    # Gentle S-curve midtone snap so lifted shadows don't feel milky
    lum2 = 0.2126 * rgb_lifted[:, :, 0] + 0.7152 * rgb_lifted[:, :, 1] + 0.0722 * rgb_lifted[:, :, 2]
    s_curve = np.clip(lum2 + 0.055 * (lum2 - 0.5) * (1.0 - np.abs(2.0 * lum2 - 1.0)), 0.0, 1.0)
    ratio2 = np.where(lum2 > 1e-4, s_curve / np.maximum(lum2, 1e-4), 1.0)
    rgb_lifted = np.clip(rgb_lifted * ratio2[:, :, None], 0.0, 1.0)

    # Local micro-contrast clarity on interior pixels
    lum_u8 = np.clip(np.rint(lum2 * 255.0), 0, 255).astype(np.uint8)
    lum_blur = np.asarray(Image.fromarray(lum_u8, mode="L").filter(ImageFilter.GaussianBlur(radius=6.0)), dtype=np.float32) / 255.0
    interior_weight = np.clip((alpha - 0.45) / 0.55, 0.0, 1.0)
    lum_clarity = np.clip(lum2 + 0.42 * (lum2 - lum_blur) * interior_weight, 0.0, 1.0)
    ratio_c = np.where(lum2 > 1e-4, lum_clarity / np.maximum(lum2, 1e-4), 1.0)
    rgb_clarity = np.clip(rgb_lifted * ratio_c[:, :, None], 0.0, 1.0)

    # Controlled chroma boost (stronger on muted midtones, gentler on already-saturated hues)
    lum3 = 0.2126 * rgb_clarity[:, :, 0] + 0.7152 * rgb_clarity[:, :, 1] + 0.0722 * rgb_clarity[:, :, 2]
    chroma = rgb_clarity - lum3[:, :, None]
    rgb_vivid = np.clip(lum3[:, :, None] + chroma * (1.16 + 0.08 * darkness), 0.0, 1.0)

    return rgb_vivid * 255.0


def generate_high_contrast_icon(src_path: Path, is_wide_banner: bool = False) -> Image.Image | dict[int, Image.Image]:
    """
    Produce High-Contrast Color + Dual-Stroke Contour icon(s) from a 512px source PNG.
    Returns {512: Image, 256: Image} for square icons, or single 512x128 Image for banner.
    """
    with Image.open(src_path) as im:
        src = im.convert("RGBA")

    w, h = src.size
    pad = 12
    padded = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    padded.paste(src, (pad, pad), src)
    arr = np.asarray(padded, dtype=np.float32)

    enhanced_rgb = _enhance_rgb_high_contrast(arr)
    subj_alpha = np.clip(arr[:, :, 3] / 255.0, 0.0, 1.0)

    # Distance from foreground subject mask
    fg_mask = subj_alpha >= 0.42
    max_r = 7 if not is_wide_banner else 5
    dist = _separable_edt(fg_mask, max_radius=max_r)

    # Dual-stroke contour layer underneath subject:
    # - 0..2.1px: dark sepia-ink keyline (#120E0C) so bright steel/crystal edges separate from rim
    # - 2.1..5.8px: warm ivory highlight rim (#FFF4DF) with smooth outer AA feather
    ink_rgb = np.array([18.0, 14.0, 12.0], dtype=np.float32)
    rim_rgb = np.array([255.0, 244.0, 223.0], dtype=np.float32)

    ink_to_rim = np.clip((dist - 1.6) / 1.1, 0.0, 1.0)[:, :, None]
    contour_rgb = ink_rgb[None, None, :] * (1.0 - ink_to_rim) + rim_rgb[None, None, :] * ink_to_rim

    outer_edge = 5.4 if not is_wide_banner else 3.8
    feather = 1.2
    contour_alpha = np.clip((outer_edge + feather - dist) / feather, 0.0, 1.0)
    # Keep contour opaque beneath subject semi-transparent edge to eliminate black fringes
    contour_alpha = np.maximum(contour_alpha, np.where(subj_alpha > 0.05, 0.95, 0.0))

    # Alpha-over composite: Subject OVER Contour
    out_alpha = subj_alpha + contour_alpha * (1.0 - subj_alpha)
    safe_a = np.maximum(out_alpha, 1e-5)[:, :, None]
    out_rgb = (
        enhanced_rgb * subj_alpha[:, :, None]
        + contour_rgb * (contour_alpha * (1.0 - subj_alpha))[:, :, None]
    ) / safe_a

    out_rgba = np.zeros_like(arr, dtype=np.uint8)
    out_rgba[:, :, :3] = np.clip(np.rint(out_rgb), 0, 255).astype(np.uint8)
    out_rgba[:, :, 3] = np.clip(np.rint(out_alpha * 255.0), 0, 255).astype(np.uint8)
    out_im = Image.fromarray(out_rgba, mode="RGBA")

    if is_wide_banner:
        # Keep exact source dimensions (512x128) centered with slight downscale so contour never clips
        bx0, by0, bx1, by1 = out_im.getbbox() or (0, 0, out_im.width, out_im.height)
        cropped = out_im.crop((bx0, by0, bx1, by1))
        cw, ch = cropped.size
        scale = min((w - 8) / float(cw), (h - 8) / float(ch))
        nw, nh = max(1, round(cw * scale)), max(1, round(ch * scale))
        resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.paste(resized, ((w - nw) // 2, (h - nh) // 2), resized)
        return canvas

    return _reframe_premultiplied(
        out_im,
        out_sizes=(512, 256),
        target_fill=0.92,
        optical_cy=0.46,
        margin_ratio=0.04,
        monochrome_pure_white=False,
    )


def _infill_foreground_rgb(rgb_f: np.ndarray, fg_mask: np.ndarray, iters: int = 8) -> np.ndarray:
    """Propagate foreground RGB slightly outward so smoothing/Sobel sees zero background step edge."""
    filled = rgb_f.copy()
    valid = fg_mask.copy()
    for _ in range(iters):
        if valid.all():
            break
        # 4-neighbor average into invalid border pixels
        sum_rgb = np.zeros_like(filled)
        cnt = np.zeros(valid.shape, dtype=np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ys = slice(max(0, dy), filled.shape[0] + min(0, dy))
            xs = slice(max(0, dx), filled.shape[1] + min(0, dx))
            yd = slice(max(0, -dy), filled.shape[0] + min(0, -dy))
            xd = slice(max(0, -dx), filled.shape[1] + min(0, -dx))
            m = valid[ys, xs]
            sum_rgb[yd, xd] += filled[ys, xs] * m[:, :, None]
            cnt[yd, xd] += m.astype(np.float32)
        update = (~valid) & (cnt > 0.0)
        if not update.any():
            break
        filled[update] = sum_rgb[update] / cnt[update, None]
        valid[update] = True
    return filled


def generate_monochrome_icon(src_path: Path) -> Image.Image:
    """
    Convert a 512px rendered icon into a clean pure-white Sign/Blueprint pictogram
    with scale-aware structural interior linework (256x256 RGBA, pure white RGB).
    """
    with Image.open(src_path) as im:
        src = im.convert("RGBA")

    w, h = src.size
    pad = 12
    padded = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    padded.paste(src, (pad, pad), src)
    arr = np.asarray(padded, dtype=np.float32)

    alpha = np.clip(arr[:, :, 3] / 255.0, 0.0, 1.0)
    fg_raw = alpha >= 0.35

    # Clean outer silhouette with tiny hole fill + gentle smooth ramp
    sil_closed = _morph_erode(_morph_dilate(fg_raw, 2), 2)
    sil_u8 = (sil_closed.astype(np.float32) * 255.0).astype(np.uint8)
    sil_blur = np.asarray(Image.fromarray(sil_u8, mode="L").filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0
    sil_alpha = np.clip((sil_blur - 0.32) / 0.36, 0.0, 1.0)

    # Interior safe zone: at least 6px inside outer silhouette so outer boundary stays solid
    dist_inside = _separable_edt(~sil_closed, max_radius=9)
    interior_zone = dist_inside >= 6.0

    carve_mask = np.zeros(alpha.shape, dtype=np.float32)
    interior_count = int(interior_zone.sum())
    if interior_count > 400:
        # Infill RGB past silhouette edge so Median/Gaussian never picks up black background step
        rgb_infilled = _infill_foreground_rgb(arr[:, :, :3], fg_raw, iters=8)
        rgb_u8 = np.clip(np.rint(rgb_infilled), 0, 255).astype(np.uint8)
        # Denoise fine masonry/wood grain while retaining structural seams & metal bands
        smooth_im = Image.fromarray(rgb_u8, mode="RGB").filter(ImageFilter.MedianFilter(size=5)).filter(
            ImageFilter.GaussianBlur(radius=1.4)
        )
        sm = np.asarray(smooth_im, dtype=np.float32) / 255.0
        lum = 0.2126 * sm[:, :, 0] + 0.7152 * sm[:, :, 1] + 0.0722 * sm[:, :, 2]
        c_rg = sm[:, :, 0] - sm[:, :, 1]
        c_yb = 0.5 * (sm[:, :, 0] + sm[:, :, 1]) - sm[:, :, 2]

        def sobel_mag(ch: np.ndarray) -> np.ndarray:
            gx = (
                -ch[:-2, :-2] + ch[:-2, 2:]
                - 2.0 * ch[1:-1, :-2] + 2.0 * ch[1:-1, 2:]
                - ch[2:, :-2] + ch[2:, 2:]
            )
            gy = (
                -ch[:-2, :-2] - 2.0 * ch[:-2, 1:-1] - ch[:-2, 2:]
                + ch[2:, :-2] + 2.0 * ch[2:, 1:-1] + ch[2:, 2:]
            )
            out = np.zeros_like(ch)
            out[1:-1, 1:-1] = np.sqrt(gx * gx + gy * gy) * 0.25
            return out

        grad = np.maximum(sobel_mag(lum), 0.75 * np.hypot(sobel_mag(c_rg), sobel_mag(c_yb)))
        grad_int = grad * interior_zone.astype(np.float32)
        vals = grad_int[interior_zone]

        # Adaptive threshold calibrated by percentile with physical gradient floor
        p82 = float(np.percentile(vals, 82))
        thresh = max(0.068, min(0.18, p82))
        edges = (grad_int >= thresh) & interior_zone

        # Remove fine single-pixel noise speckles via opening, then thicken structural creases
        cleaned = _morph_dilate(_morph_erode(edges, 1), 1)
        thickened = _morph_dilate(cleaned, 2) & interior_zone

        # Enforce balanced carving density (never shred thin details, ensure bulky shapes have lines)
        carve_ratio = float(thickened.sum()) / float(interior_count)
        if carve_ratio > 0.30:
            thresh_hi = max(thresh * 1.45, float(np.percentile(vals, 90)))
            edges = (grad_int >= thresh_hi) & interior_zone
            cleaned = _morph_dilate(_morph_erode(edges, 1), 1)
            thickened = _morph_dilate(cleaned, 1) & interior_zone
        elif carve_ratio < 0.04 and interior_count > 12000:
            thresh_lo = max(0.042, float(np.percentile(vals, 74)))
            edges = (grad_int >= thresh_lo) & interior_zone
            cleaned = _morph_dilate(_morph_erode(edges, 1), 1)
            thickened = _morph_dilate(cleaned, 2) & interior_zone

        # Close tiny isolated islands inside carved grooves by smoothing slightly
        carve_u8 = (thickened.astype(np.float32) * 255.0).astype(np.uint8)
        carve_mask = (
            np.asarray(Image.fromarray(carve_u8, mode="L").filter(ImageFilter.GaussianBlur(radius=0.8)), dtype=np.float32)
            / 255.0
        )

    mono_alpha = np.clip(sil_alpha * (1.0 - 0.94 * carve_mask), 0.0, 1.0)
    out_rgba = np.full((arr.shape[0], arr.shape[1], 4), 255, dtype=np.uint8)
    out_rgba[:, :, 3] = np.clip(np.rint(mono_alpha * 255.0), 0, 255).astype(np.uint8)
    out_im = Image.fromarray(out_rgba, mode="RGBA")

    framed = _reframe_premultiplied(
        out_im,
        out_sizes=(256,),
        target_fill=0.86,
        optical_cy=0.50,
        margin_ratio=0.07,
        monochrome_pure_white=True,
    )
    return framed[256]


def _extract_stem_display_names() -> dict[str, str]:
    """
    Parse C++ source tables in FantisProgressionContent.cpp and FantisVisualPatcher.cpp
    to recover exact FantisFactory display names for icon stems.
    """
    stem_names: dict[str, str] = {
        "Tape_Medieval": "Bard's Guild Mixtape",
        "Shop_GuildCrestBanner": "Guild Crest Banner",
        "Finish_Natural": "Natural Artisan Finish",
        "Finish_Copper": "Burnished Copper Finish",
        "Finish_SunGold": "Gilded Sun-Gold Finish",
        "Finish_Mithril": "Polished Mithril Finish",
        "Finish_WroughtIron": "Dark Wrought Iron Finish",
        "Finish_RawForged": "Raw Forged Finish",
    }

    prog_cpp = (REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "FantisProgressionContent.cpp").read_text(
        encoding="utf-8", errors="ignore"
    )
    vis_cpp = (REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "FantisVisualPatcher.cpp").read_text(
        encoding="utf-8", errors="ignore"
    )

    def register_icon_name(icon_str: str, disp: str) -> None:
        m = re.search(r"T_Icon_([A-Za-z0-9_]+?)(?:_(?:256|512))?(?:\.|$)", icon_str)
        if m and disp:
            stem = m.group(1)
            stem_names.setdefault(stem, disp)

    # 1. kItemOverrides entries: { Desc, TEXT("Name"), TEXT("Abbr"), TEXT("Desc"), Mesh, SmallIcon, BigIcon, Label }
    for m in re.finditer(
        r'\{\s*[^,\n]+,\s*TEXT\("([^"]+)"\)\s*,\s*TEXT\("[^"]*"\)\s*,\s*TEXT\("[^"]*"\)\s*,[^;]+?(/FantisFactory(?:Icons|Media)?/[^"]+?T_Icon_[^"]+)',
        prog_cpp,
        re.S,
    ):
        register_icon_name(m.group(2), m.group(1))

    # 2. Build descriptor path -> icon stem from FantisVisualPatcher.cpp
    desc_to_stem: dict[str, str] = {}
    for m in re.finditer(r"FFantisVisualOverride\s+O\s*;(.*?)return\s+O\s*;", vis_cpp, re.S):
        blk = m.group(1)
        dm = re.search(r'TargetDescriptorClassPath\s*=\s*TEXT\("([^"]+)"\)', blk)
        bm = re.search(r'TargetBuildableClassPath\s*=\s*TEXT\("([^"]+)"\)', blk)
        im = re.search(r'T_Icon_([A-Za-z0-9_]+?)_(?:256|512)', blk)
        if im:
            if dm:
                desc_to_stem[dm.group(1)] = im.group(1)
            if bm:
                desc_to_stem[bm.group(1)] = im.group(1)

    for m in re.finditer(
        r'\{\s*FName\([^)]+\)\s*,\s*TEXT\("([^"]+)"\)\s*,\s*TEXT\("([^"]+)"\)[^}]*?T_Icon_([A-Za-z0-9_]+?)_(?:256|512)',
        vis_cpp,
        re.S,
    ):
        desc_to_stem[m.group(1)] = m.group(3)
        desc_to_stem[m.group(2)] = m.group(3)

    for m in re.finditer(
        r'MakeTier3Override\([^;]*?TEXT\("([^"]+)"\)\s*,\s*TEXT\("([^"]+)"\)[^;]*?T_Icon_([A-Za-z0-9_]+?)_(?:256|512)',
        vis_cpp,
        re.S,
    ):
        desc_to_stem[m.group(1)] = m.group(3)
        desc_to_stem[m.group(2)] = m.group(3)

    # 3. Map buildable/item display names in FantisProgressionContent.cpp to stems via desc_to_stem
    for m in re.finditer(r'\{\s*TEXT\("(/Game/FactoryGame/[^"]+)"\)\s*,\s*TEXT\("([^"]+)"\)', prog_cpp):
        target_cls, disp = m.group(1), m.group(2)
        stem = desc_to_stem.get(target_cls)
        if not stem and "/Build_" in target_cls:
            stem = desc_to_stem.get(target_cls.replace("/Build_", "/Desc_").replace(".Build_", ".Desc_"))
        if stem:
            stem_names.setdefault(stem, disp)

    # 4. Native C++ descriptors
    for _, _, disp, icon_path in NATIVE_DESCRIPTORS:
        register_icon_name(icon_path, disp)

    return stem_names


def _humanize_stem(stem: str) -> str:
    """Convert T_Icon stem like 'StoneFoundation_8x2' or 'Mk3' into clean readable title."""
    s = stem.replace("_", " ")
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s)
    s = re.sub(r"\bMk\s*(\d+)\b", r"Mk.\1", s, flags=re.I)
    s = re.sub(r"\bPhase\s*(\d+)\b", r"Phase \1", s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _collect_source_icons() -> tuple[list[tuple[str, Path, Path | None]], Path]:
    """
    Collect all 450 square source icons (512px path, optional 256px path)
    plus the wide Shop Guild Crest Banner path.
    """
    data = json.loads(BASE_MANIFEST_PATH.read_text(encoding="utf-8"))
    by_name = {entry["name"]: entry for entry in data.get("icons", []) if entry.get("kind", "icon") == "icon"}

    square_sources: list[tuple[str, Path, Path | None]] = []
    for name, entry_512 in sorted(by_name.items()):
        if not name.endswith("_512") or not name.startswith("T_Icon_"):
            continue
        stem = name.removeprefix("T_Icon_").removesuffix("_512")
        p512 = REPO_ROOT / entry_512["file"]
        name_256 = f"{name[:-4]}_256"
        p256 = REPO_ROOT / by_name[name_256]["file"] if name_256 in by_name else None
        square_sources.append((stem, p512, p256))

    if TAPE_ICON_PATH.exists():
        square_sources.append(("Tape_Medieval", TAPE_ICON_PATH, None))

    square_sources.sort(key=lambda x: x[0])

    banner_entry = by_name.get(BANNER_ICON_NAME)
    if banner_entry is None:
        raise FileNotFoundError(f"Missing {BANNER_ICON_NAME} in {BASE_MANIFEST_PATH}")
    banner_path = REPO_ROOT / banner_entry["file"]

    return square_sources, banner_path


def _write_manifests(square_sources: list[tuple[str, Path, Path | None]], banner_path: Path) -> None:
    """Write deterministic append-only icon_library_manifest.json and HC UE import manifest."""
    HC_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    MONO_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_LIB_MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Preserve any previously assigned IDs (append-only save-game safety!)
    existing_key_to_id: dict[str, int] = {}
    used_ids: set[int] = set()
    if ICON_LIB_MANIFEST_PATH.exists():
        prev = json.loads(ICON_LIB_MANIFEST_PATH.read_text(encoding="utf-8"))
        for row in prev.get("entries", []):
            key = row.get("key")
            eid = row.get("id")
            if isinstance(key, str) and isinstance(eid, int) and eid > 0:
                existing_key_to_id[key] = eid
                used_ids.add(eid)

    next_mono_id = 1000
    next_desc_id = 2000

    def alloc_id(key: str, is_mono: bool) -> int:
        nonlocal next_mono_id, next_desc_id
        if key in existing_key_to_id:
            return existing_key_to_id[key]
        if is_mono:
            while next_mono_id in used_ids:
                next_mono_id += 1
            used_ids.add(next_mono_id)
            return next_mono_id
        while next_desc_id in used_ids:
            next_desc_id += 1
        used_ids.add(next_desc_id)
        return next_desc_id

    stem_names = _extract_stem_display_names()
    lib_entries: list[dict[str, Any]] = []
    ue_icons: list[dict[str, str]] = []

    for stem, _, _ in square_sources:
        hc_512_name = f"T_Icon_HC_{stem}_512"
        hc_256_name = f"T_Icon_HC_{stem}_256"
        mono_256_name = f"T_Icon_Mono_{stem}_256"

        ue_icons.append(
            {
                "name": hc_256_name,
                "dest_folder": "/FantisFactoryIcons/UI/IconsHC",
                "file": str((HC_EXPORT_DIR / f"{hc_256_name}.png").relative_to(REPO_ROOT)),
                "kind": "icon",
            }
        )
        ue_icons.append(
            {
                "name": hc_512_name,
                "dest_folder": "/FantisFactoryIcons/UI/IconsHC",
                "file": str((HC_EXPORT_DIR / f"{hc_512_name}.png").relative_to(REPO_ROOT)),
                "kind": "icon_compressed",
            }
        )
        ue_icons.append(
            {
                "name": mono_256_name,
                "dest_folder": "/FantisFactoryIcons/UI/IconsMono",
                "file": str((MONO_EXPORT_DIR / f"{mono_256_name}.png").relative_to(REPO_ROOT)),
                "kind": "icon",
            }
        )

        mono_key = f"mono:{stem}"
        mono_id = alloc_id(mono_key, is_mono=True)
        display_name = stem_names.get(stem, _humanize_stem(stem))
        lib_entries.append(
            {
                "id": mono_id,
                "key": mono_key,
                "icon_type": "ESIT_Monochrome",
                "icon_name": display_name,
                "display_name_override": True,
                "texture": f"/FantisFactoryIcons/UI/IconsMono/{mono_256_name}.{mono_256_name}",
                "item_descriptor": "",
                "hidden": False,
                "search_only": False,
                "animated": False,
            }
        )

    # Wide banner HC icon
    hc_banner_name = "T_Icon_HC_Shop_GuildCrestBanner"
    ue_icons.append(
        {
            "name": hc_banner_name,
            "dest_folder": "/FantisFactoryIcons/UI/IconsHC",
            "file": str((HC_EXPORT_DIR / f"{hc_banner_name}.png").relative_to(REPO_ROOT)),
            "kind": "icon",
        }
    )

    # Native C++ FantisFactory descriptors
    for desc_cls, icon_type, disp_name, tex_path in NATIVE_DESCRIPTORS:
        desc_key = f"desc:{desc_cls}"
        desc_id = alloc_id(desc_key, is_mono=False)
        lib_entries.append(
            {
                "id": desc_id,
                "key": desc_key,
                "icon_type": icon_type,
                "icon_name": disp_name,
                "display_name_override": False,
                "texture": tex_path,
                "item_descriptor": desc_cls,
                "hidden": False,
                "search_only": False,
                "animated": False,
            }
        )

    lib_entries.sort(key=lambda e: e["id"])
    ICON_LIB_MANIFEST_PATH.write_text(
        json.dumps({"version": 1, "entries": lib_entries}, indent=2) + "\n",
        encoding="utf-8",
    )

    ue_manifest = {
        "materials": [],
        "derived_materials": [],
        "material_instances": [],
        "icons": ue_icons,
        "meshes": [],
        "sound_waves": [],
        "icon_library": {
            "asset_path": "/FantisFactory/UI/IconLibrary/FF_IconLibrary",
            "manifest": str(ICON_LIB_MANIFEST_PATH.relative_to(REPO_ROOT)),
        },
        "save_dirs": [
            "/FantisFactoryIcons/UI/IconsHC",
            "/FantisFactoryIcons/UI/IconsMono",
            "/FantisFactory/UI/IconLibrary",
        ],
    }
    HC_UE_MANIFEST_PATH.write_text(
        json.dumps(ue_manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"[manifests] Wrote {len(lib_entries)} IconLibrary entries -> {ICON_LIB_MANIFEST_PATH.relative_to(REPO_ROOT)} "
        f"and {len(ue_icons)} icon textures -> {HC_UE_MANIFEST_PATH.relative_to(REPO_ROOT)}."
    )


def run_generate() -> None:
    square_sources, banner_path = _collect_source_icons()
    HC_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    MONO_EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    t0 = time.monotonic()
    total = len(square_sources)
    for idx, (stem, p512, _) in enumerate(square_sources, 1):
        hc_pair = generate_high_contrast_icon(p512, is_wide_banner=False)
        assert isinstance(hc_pair, dict)
        hc_pair[512].save(HC_EXPORT_DIR / f"T_Icon_HC_{stem}_512.png", format="PNG")
        hc_pair[256].save(HC_EXPORT_DIR / f"T_Icon_HC_{stem}_256.png", format="PNG")

        mono_img = generate_monochrome_icon(p512)
        mono_img.save(MONO_EXPORT_DIR / f"T_Icon_Mono_{stem}_256.png", format="PNG")

        if idx % 75 == 0 or idx == total:
            print(f"[generate] {idx}/{total} stems processed ({time.monotonic() - t0:.1f}s)")

    banner_hc = generate_high_contrast_icon(banner_path, is_wide_banner=True)
    assert isinstance(banner_hc, Image.Image)
    banner_hc.save(HC_EXPORT_DIR / "T_Icon_HC_Shop_GuildCrestBanner.png", format="PNG")

    _write_manifests(square_sources, banner_path)


def _measure(path: Path, alpha_thresh: int = 12) -> tuple[float, float, float, float, bool, int, int]:
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        w, h = rgba.size
        alpha = np.asarray(rgba)[:, :, 3]
    ys, xs = np.where(alpha > alpha_thresh)
    if len(xs) == 0:
        return (0.0, 0.0, 0.0, 0.5, False, w, h)
    bw = int(xs.max() - xs.min() + 1)
    bh = int(ys.max() - ys.min() + 1)
    fw = bw / float(w)
    fh = bh / float(h)
    cy = ((float(ys.min()) + float(ys.max()) + 1.0) * 0.5) / float(h)
    clipped = bool(
        (alpha[0, :] > alpha_thresh).any()
        or (alpha[-1, :] > alpha_thresh).any()
        or (alpha[:, 0] > alpha_thresh).any()
        or (alpha[:, -1] > alpha_thresh).any()
    )
    return (max(fw, fh), fw, fh, cy, clipped, w, h)


def _render_qa_hc_compare(qa_path: Path, square_sources: list[tuple[str, Path, Path | None]]) -> None:
    by_stem = {stem: p512 for stem, p512, _ in square_sources}
    sample_stems = [
        "SpentVoidAsh",
        "DoorWall_Iron_Side",
        "SteamBoiler",
        "StoneBloomery",
        "WoodcuttersAxe",
        "TimberPlanks",
        "RawQuartz",
        "Paleberry",
        "AetherWingHarness",
        "BrassFoundry",
        "ClockworkPump",
        "SpireOfAscension_Phase5",
    ]
    # Include backdrops: Dark Vanilla (#1E1E1E), Steampunk Mahogany (#20120B), Light Vellum (#E6D5B8)
    bgs = [(30, 30, 34, 255), (32, 18, 11, 255), (230, 213, 184, 255)]
    bg_names = ["Vanilla Slot", "Mahogany UI", "Parchment"]

    row_h = 152
    col_w = 148
    label_w = 210
    pad = 10
    cols = len(bgs) * 2  # Std + HC for each backdrop
    w_tot = label_w + cols * col_w + pad * 2
    h_tot = 44 + len(sample_stems) * row_h + pad
    sheet = Image.new("RGBA", (w_tot, h_tot), (20, 20, 24, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 14)
    except Exception:
        font = ImageFont.load_default()

    for b_idx, b_name in enumerate(bg_names):
        x_base = label_w + b_idx * 2 * col_w
        draw.text((x_base + 24, 14), f"{b_name}: STD", fill=(210, 210, 215, 255), font=font)
        draw.text((x_base + col_w + 24, 14), f"{b_name}: HC", fill=(255, 224, 140, 255), font=font)

    for r_idx, stem in enumerate(sample_stems):
        y0 = 44 + r_idx * row_h
        draw.text((12, y0 + 56), stem[:24], fill=(235, 225, 200, 255), font=font)
        std_p = by_stem.get(stem)
        hc_p = HC_EXPORT_DIR / f"T_Icon_HC_{stem}_512.png"
        if not std_p or not std_p.exists() or not hc_p.exists():
            continue
        with Image.open(std_p) as sim:
            std_big = sim.convert("RGBA").resize((104, 104), Image.Resampling.LANCZOS)
            std_sm = sim.convert("RGBA").resize((42, 42), Image.Resampling.LANCZOS)
        with Image.open(hc_p) as him:
            hc_big = him.convert("RGBA").resize((104, 104), Image.Resampling.LANCZOS)
            hc_sm = him.convert("RGBA").resize((42, 42), Image.Resampling.LANCZOS)

        for b_idx, bg_col in enumerate(bgs):
            x_std = label_w + b_idx * 2 * col_w
            x_hc = x_std + col_w
            draw.rectangle((x_std + 4, y0 + 4, x_std + col_w - 6, y0 + row_h - 6), fill=bg_col, outline=(85, 75, 65, 255))
            draw.rectangle((x_hc + 4, y0 + 4, x_hc + col_w - 6, y0 + row_h - 6), fill=bg_col, outline=(180, 145, 70, 255))
            sheet.paste(std_big, (x_std + 8, y0 + 20), std_big)
            sheet.paste(std_sm, (x_std + 98, y0 + 96), std_sm)
            sheet.paste(hc_big, (x_hc + 8, y0 + 20), hc_big)
            sheet.paste(hc_sm, (x_hc + 98, y0 + 96), hc_sm)

    qa_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(qa_path, format="PNG")
    print(f"[QA] Saved HC comparison sheet -> {qa_path}")


def _render_qa_mono_grid(qa_path: Path) -> None:
    sample_stems = [
        "SpentVoidAsh",
        "DoorWall_Iron_Side",
        "SteamBoiler",
        "StoneBloomery",
        "WoodcuttersAxe",
        "TimberPlanks",
        "RawQuartz",
        "Paleberry",
        "AetherWingHarness",
        "BrassFoundry",
        "ClockworkPump",
        "SpireOfAscension_Phase5",
    ]
    tints = [
        ("White / Black", (255, 255, 255), (18, 20, 24, 255)),
        ("Amber / Walnut", (255, 168, 48), (32, 20, 14, 255)),
        ("Ink / Caution", (20, 18, 16), (240, 198, 64, 255)),
    ]
    cell = 136
    label_w = 210
    w_tot = label_w + len(tints) * cell + 20
    h_tot = 40 + len(sample_stems) * cell + 10
    sheet = Image.new("RGBA", (w_tot, h_tot), (24, 24, 28, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 14)
    except Exception:
        font = ImageFont.load_default()

    for t_idx, (t_label, _, _) in enumerate(tints):
        draw.text((label_w + t_idx * cell + 12, 12), t_label, fill=(220, 220, 225, 255), font=font)

    for r_idx, stem in enumerate(sample_stems):
        y0 = 40 + r_idx * cell
        draw.text((12, y0 + 52), stem[:24], fill=(230, 225, 210, 255), font=font)
        mp = MONO_EXPORT_DIR / f"T_Icon_Mono_{stem}_256.png"
        if not mp.exists():
            continue
        with Image.open(mp) as mim:
            arr = np.asarray(mim.convert("RGBA").resize((112, 112), Image.Resampling.LANCZOS), dtype=np.uint8)
        a = arr[:, :, 3]
        for t_idx, (_, fg_rgb, bg_col) in enumerate(tints):
            x0 = label_w + t_idx * cell
            draw.rectangle((x0 + 4, y0 + 4, x0 + cell - 6, y0 + cell - 6), fill=bg_col, outline=(80, 80, 90, 255))
            tinted = np.zeros_like(arr)
            tinted[:, :, 0] = fg_rgb[0]
            tinted[:, :, 1] = fg_rgb[1]
            tinted[:, :, 2] = fg_rgb[2]
            tinted[:, :, 3] = a
            tim = Image.fromarray(tinted, mode="RGBA")
            sheet.paste(tim, (x0 + 12, y0 + 12), tim)

    qa_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(qa_path, format="PNG")
    print(f"[QA] Saved Monochrome sign grid -> {qa_path}")


def run_audit(qa_hc: Path | None, qa_mono: Path | None) -> int:
    square_sources, _ = _collect_source_icons()
    hc_bad: list[tuple[str, float, bool]] = []
    mono_bad: list[tuple[str, float, bool, int]] = []
    hc_fills: list[float] = []
    mono_fills: list[float] = []

    for stem, _, _ in square_sources:
        for sz in (512, 256):
            hp = HC_EXPORT_DIR / f"T_Icon_HC_{stem}_{sz}.png"
            if not hp.exists():
                hc_bad.append((hp.name, 0.0, False))
                continue
            mf, _, _, _, clipped, w, h = _measure(hp)
            if sz == 512:
                hc_fills.append(mf)
            if mf < 0.89 or mf > 0.95 or clipped or w != sz or h != sz:
                hc_bad.append((hp.name, mf, clipped))

        mp = MONO_EXPORT_DIR / f"T_Icon_Mono_{stem}_256.png"
        if not mp.exists():
            mono_bad.append((mp.name, 0.0, False, 0))
            continue
        mf, _, _, _, clipped, w, h = _measure(mp)
        mono_fills.append(mf)
        with Image.open(mp) as mim:
            m_arr = np.asarray(mim.convert("RGBA"))
            min_rgb = int(m_arr[:, :, :3].min())
        if mf < 0.82 or mf > 0.91 or clipped or w != 256 or h != 256 or min_rgb != 255:
            mono_bad.append((mp.name, mf, clipped, min_rgb))

    banner_hc = HC_EXPORT_DIR / "T_Icon_HC_Shop_GuildCrestBanner.png"
    bw, bh = (0, 0)
    if banner_hc.exists():
        with Image.open(banner_hc) as bim:
            bw, bh = bim.size

    print(
        f"[audit] HC square pairs={len(square_sources)} ({len(square_sources)*2} PNGs): "
        f"min_fill={min(hc_fills):.3f}, med={float(np.median(hc_fills)):.3f}, max={max(hc_fills):.3f}, "
        f"violations={len(hc_bad)}, banner={bw}x{bh}"
    )
    print(
        f"[audit] Mono icons={len(square_sources)}: "
        f"min_fill={min(mono_fills):.3f}, med={float(np.median(mono_fills)):.3f}, max={max(mono_fills):.3f}, "
        f"violations={len(mono_bad)}"
    )
    for row in hc_bad[:10]:
        print("  HC VIOLATION:", row)
    for row in mono_bad[:10]:
        print("  MONO VIOLATION:", row)

    if qa_hc is not None:
        _render_qa_hc_compare(qa_hc, square_sources)
    if qa_mono is not None:
        _render_qa_mono_grid(qa_mono)

    if hc_bad or mono_bad or (bw, bh) != (512, 128):
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate High-Contrast & Monochrome icons for FantisFactory.")
    parser.add_argument("--generate", action="store_true", help="Generate all HC and Monochrome PNGs + manifests.")
    parser.add_argument("--audit", action="store_true", help="Audit fill/clip/pure-white invariants.")
    parser.add_argument("--qa-hc", type=Path, default=None, help="Output path for HC comparison contact sheet.")
    parser.add_argument("--qa-mono", type=Path, default=None, help="Output path for Monochrome contact sheet.")
    args = parser.parse_args()

    if not args.generate and not args.audit:
        args.generate = True
        args.audit = True

    if args.generate:
        run_generate()

    if args.audit:
        return run_audit(args.qa_hc, args.qa_mono)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
