#!/usr/bin/env python3
"""
Regenerate FantisFactory's 24 procedural/broken tiling 2D PBR materials using
the local Comfy Tatami pipeline (`tatami-pbr`, ComfyUI Main v0.49.0+ on port 8188).

Features:
  - Wave 1 (8 core shared materials, 1024x1024)
  - Wave 2 (9 Customizer architectural foundations/walls/roofs, 2048x2048; excludes M_FF_PolishedMarble)
  - Wave 3 (7 fabrics & secondary organics, 1024x1024)
  - For 2048x2048 materials: generates SDXL seamless base at native 1024x1024 (avoids SDXL 2048
    duplication artifacts), frees VRAM, then runs Comfy Tatami at full 2048x2048 (with safe
    fallback if VRAM/OOM occurs).
  - Physically calibrated Metallic channel packing (dielectric, crevice-modulated pure metal,
    and hue-segmented verdigris patina copper) + gentle albedo/roughness guardrails matching
    FantisFactory's established palette across 1,500+ mesh slots.
  - Stages all outputs under `assets/textures/tatami_staging/` and renders side-by-side
    Before/After + 2x2 Tiled + NormalDX + ORM QA contact sheets before promoting.

Usage:
  .venv/bin/python tools/models/regenerate_tatami_materials.py --names M_FF_Brass M_FF_PatinaCopperRoof M_FF_ThatchedStraw
  .venv/bin/python tools/models/regenerate_tatami_materials.py --wave 1
  .venv/bin/python tools/models/regenerate_tatami_materials.py --wave 2
  .venv/bin/python tools/models/regenerate_tatami_materials.py --wave 3
  .venv/bin/python tools/models/regenerate_tatami_materials.py --recalibrate-only --wave all
  .venv/bin/python tools/models/regenerate_tatami_materials.py --promote --build-ue-manifest
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageOps

REPO_ROOT = Path(__file__).resolve().parents[2]
STAGING_ROOT = REPO_ROOT / "assets" / "textures" / "tatami_staging"
BACKUP_ROOT = REPO_ROOT / "assets" / "textures" / "backup_pre_tatami"
TATAMI_CLI = Path("/home/drakkhis/.local/bin/tatami-pbr")
TATAMI_BASE_DIR = Path("/mnt/Workspace/AI/tatami-pbr")
COMFY_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188")


@dataclass(frozen=True)
class MaterialSpec:
    name: str
    wave: int
    size: int
    rel_dir: str  # relative to REPO_ROOT
    stem: str  # e.g. T_FF_Brass
    prompt: str
    seed: int
    metallic_mode: str = "dielectric"  # dielectric | metal_pure | patina_copper
    metal_base: float = 0.0
    roughness_range: tuple[float, float] = (0.35, 0.92)
    # Optional gentle target luminance / color alignment (None = preserve Tatami delit albedo)
    target_luma: float | None = None
    luma_strength: float = 0.0
    tint_rgb: tuple[float, float, float] | None = None
    tint_strength: float = 0.0
    saturation_scale: float = 1.0
    equalize_lighting: float = 0.0  # 0..1 periodic low-freq illumination leveling (kills broad tiling bands)
    heal_seams: bool = False  # 50%-rolled SDXL cross-seam inpaint + periodic overscan Tatami crop
    negative_extra: str = ""
    old_rel_dir: str | None = None  # only if replacing a different folder (e.g. Metal035)
    old_stem: str | None = None
    source_manifest: str = "assets/packs/manifests/ue_import_manifest.json"
    notes: str = ""


MATERIALS: list[MaterialSpec] = [
    # =========================================================================
    # WAVE 1 — High-Leverage Core Shared Materials (1024x1024)
    # =========================================================================
    MaterialSpec(
        name="M_FF_Brass",
        wave=1,
        size=1024,
        rel_dir="assets/textures/custom/brass",
        stem="T_FF_Brass",
        prompt=(
            "flat evenly lit raw brushed antique brass metal texture macro closeup, fine directional metal brushing, "
            "subtle micro-scratches and delicate age tarnish, uniform warm golden-brass alloy surface from edge to edge, "
            "photorealistic Quixel Megascans bare brushed brass"
        ),
        negative_extra="gradient, spotlight, vignette, shiny reflection, panels, plates, seams, bolts, rivets, grid, tiles, squares, frame, green, olive",
        seed=10189,
        metallic_mode="metal_pure",
        metal_base=0.93,
        roughness_range=(0.24, 0.54),
        target_luma=0.56,
        luma_strength=0.45,
        tint_rgb=(0.78, 0.57, 0.25),
        tint_strength=0.32,
        equalize_lighting=0.75,
        notes="450 mesh slots + 29 C++ refs",
    ),
    MaterialSpec(
        name="M_FF_WroughtIron",
        wave=1,
        size=1024,
        rel_dir="assets/textures/custom/wrought_iron",
        stem="T_FF_WroughtIron",
        prompt=(
            "flat evenly lit raw dark charcoal sand-cast iron metal surface macro closeup, isotropic fine granular "
            "forged dark steel texture, subtle hammered foundry iron micro-grain and light worn gunmetal scuffs, "
            "cool neutral dark grey iron alloy from edge to edge, photorealistic Quixel Megascans cast iron"
        ),
        negative_extra="vertical lines, stripes, planks, grooves, wood, cracks, cracked mud, scales, cobbles, pebbles, polygons, panels, plates, seams, rivets, bolts, grid, tiles, green, olive, bright silver, orange rust",
        seed=10299,
        metallic_mode="metal_pure",
        metal_base=0.89,
        roughness_range=(0.36, 0.66),
        target_luma=0.22,
        luma_strength=0.55,
        tint_rgb=(0.22, 0.225, 0.24),
        tint_strength=0.35,
        saturation_scale=0.35,
        equalize_lighting=0.70,
        notes="446 mesh slots + 11 C++ refs",
    ),
    MaterialSpec(
        name="M_FF_SunGold",
        wave=1,
        size=1024,
        rel_dir="assets/textures/custom/sungold",
        stem="T_FF_SunGold",
        prompt=(
            "continuous raw burnished antique hammered medieval gold metal surface macro closeup, rich warm royal gold "
            "bullion alloy, fine hand-planished micro-facets, subtle brushed luster and delicate age scratches, "
            "uniform unsegmented solid precious metal texture, photorealistic Quixel Megascans gold"
        ),
        negative_extra="panels, plates, seams, rivets, bolts, coins, jewelry, grid, tiles, squares, bricks, rust, green patina, dark spots, frame",
        seed=10307,
        metallic_mode="metal_pure",
        metal_base=0.95,
        roughness_range=(0.18, 0.44),
        target_luma=0.66,
        luma_strength=0.45,
        tint_rgb=(0.88, 0.67, 0.20),
        tint_strength=0.28,
        notes="231 mesh slots + 14 C++ refs",
    ),
    MaterialSpec(
        name="M_FF_DarkBasalt",
        wave=1,
        size=1024,
        rel_dir="assets/textures/custom/dark_basalt",
        stem="T_FF_DarkBasalt",
        prompt=(
            "continuous raw dark volcanic charcoal basalt rock surface macro closeup, dense fine-grained igneous stone, "
            "subtle porous micro-pitting, natural crystalline mineral flecks and cleavage grain, "
            "uniform unsegmented dark stone texture, photorealistic Quixel Megascans basalt rock"
        ),
        negative_extra="bricks, blocks, mortar, panels, seams, grid, tiles, squares, snow, moss, bright white, wood",
        seed=10409,
        metallic_mode="dielectric",
        roughness_range=(0.55, 0.88),
        target_luma=0.14,
        luma_strength=0.55,
        tint_rgb=(0.12, 0.13, 0.15),
        tint_strength=0.20,
        saturation_scale=0.65,
        notes="199 mesh slots + 4 C++ refs",
    ),
    MaterialSpec(
        name="M_FF_Mahogany",
        wave=1,
        size=1024,
        rel_dir="assets/textures/custom/mahogany",
        stem="T_FF_Mahogany",
        prompt=(
            "continuous rich dark reddish-brown polished mahogany hardwood grain macro closeup, straight fine vertical "
            "wood grain fibers, warm deep burgundy-chestnut oiled wood finish, subtle natural wood pores, "
            "photorealistic Quixel Megascans dark mahogany timber"
        ),
        negative_extra="square tiles, bricks, grid, horizontal joints, nails, bolts, wavy stripes, zebra pattern, plastic, bright orange",
        seed=10511,
        metallic_mode="dielectric",
        roughness_range=(0.24, 0.48),
        target_luma=0.22,
        luma_strength=0.40,
        tint_rgb=(0.36, 0.12, 0.07),
        tint_strength=0.25,
        notes="94 mesh slots + 2 C++ refs",
    ),
    MaterialSpec(
        name="M_FF_PatinaCopper",
        wave=1,
        size=1024,
        rel_dir="assets/textures/custom/patina_copper",
        stem="T_FF_PatinaCopper",
        old_rel_dir="assets/textures/ue_ready/Metal035",
        old_stem="T_Metal035",
        prompt=(
            "flat evenly lit newly forged warm hammered antique copper-bronze metal surface macro closeup, "
            "gleaming warm reddish-copper and burnished bronze hammered metal grain with subtle fine brushed "
            "sheen and only very light subtle dark bronze tarnish and faint trace patina in tiny micro-pits, "
            "92 percent rich warm metallic copper, uniform unsegmented solid metal texture, photorealistic Quixel Megascans copper"
        ),
        negative_extra="heavy green patina, bright turquoise, cyan, teal, green crust, mossy, ornate, medallion, floral, damask, mosaic, geometric pattern, wallpaper, panels, plates, seams, tiles, bricks, grid, rivets, door, lock, flat solid color, plastic",
        seed=10697,
        metallic_mode="patina_copper",
        metal_base=0.92,
        roughness_range=(0.24, 0.52),
        target_luma=0.46,
        luma_strength=0.35,
        tint_rgb=(0.74, 0.44, 0.24),
        tint_strength=0.25,
        equalize_lighting=0.60,
        heal_seams=True,
        notes="43 mesh slots + 3 C++ refs; fresh warm hammered architectural copper matching PatinaCopperRoof",
    ),
    MaterialSpec(
        name="M_FF_Brimstone",
        wave=1,
        size=1024,
        rel_dir="assets/textures/custom/brimstone",
        stem="T_FF_Brimstone",
        prompt=(
            "solid bright golden-yellow volcanic sulfur brimstone crystal rock surface macro closeup, jagged raw "
            "crystalline lemon-yellow and amber sulfur mineral crust covering the entire surface, sharp angular "
            "sulfur crystal ridges with thin dark charcoal volcanic fissures, photorealistic Quixel Megascans sulfur rock"
        ),
        negative_extra="pebbles, smooth round stones, gravel, river rocks, boulders, polka dots, circles, grey rock field, voronoi cartoon, bricks, tiles, plastic",
        seed=10787,
        metallic_mode="dielectric",
        roughness_range=(0.30, 0.72),
        target_luma=0.60,
        luma_strength=0.35,
        tint_rgb=(0.85, 0.68, 0.12),
        tint_strength=0.25,
        notes="12 mesh slots + 2 C++ refs",
    ),
    MaterialSpec(
        name="M_FF_QuartzCrystal",
        wave=1,
        size=1024,
        rel_dir="assets/textures/custom/quartz_crystal",
        stem="T_FF_QuartzCrystal",
        prompt=(
            "natural raw milky lavender-white crystalline quartz mineral cluster surface, sharp geometric crystal facets, "
            "internal mineral striations, subtle pearlescent pale violet and white crystalline sheen, "
            "photorealistic Quixel Megascans natural gemstone mineral rock"
        ),
        negative_extra="flat pastel hexagons, voronoi diagram, cartoon, low poly, tiles, bricks",
        seed=10819,
        metallic_mode="dielectric",
        roughness_range=(0.14, 0.45),
        target_luma=0.78,
        luma_strength=0.35,
        tint_rgb=(0.84, 0.80, 0.94),
        tint_strength=0.22,
        notes="2 C++ refs + crystal machines/nodes",
    ),
    # =========================================================================
    # WAVE 2 — Architectural Foundations, Walls & Roofs (2048x2048)
    # (Excludes M_FF_PolishedMarble per user preference)
    # =========================================================================
    MaterialSpec(
        name="M_FF_PatinaCopperRoof",
        wave=2,
        size=2048,
        rel_dir="assets/textures/custom/patina_copper_roof",
        stem="T_FF_PatinaCopperRoof",
        prompt=(
            "newly built medieval-steampunk architectural flat standing-seam copper roof cladding, "
            "flat hammered warm gleaming reddish-copper metal panels separated by crisp straight parallel vertical "
            "raised standing-seam ribs, freshly forged burnished copper sheen with only very faint subtle bronze tarnish "
            "and trace verdigris tucked deep inside the narrow vertical seams, 90 percent bright fresh warm copper metal"
        ),
        negative_extra="wavy, corrugated, barrel tiles, curved tiles, terracotta, spanish roof, heavy green patina, turquoise roof, cyan, teal, heavily oxidized, mossy green, door, latch, hinge, keyhole, lock, padlock, handle, gate, window, bricks, diagonal lines",
        seed=20197,
        metallic_mode="patina_copper",
        metal_base=0.93,
        roughness_range=(0.22, 0.52),
        target_luma=0.48,
        luma_strength=0.25,
        tint_rgb=(0.74, 0.44, 0.25),
        tint_strength=0.18,
        equalize_lighting=0.45,
        heal_seams=True,
        notes="Customizer Metal Roof replacement (fresh hammered standing-seam copper with subtle seam patina)",
    ),
    MaterialSpec(
        name="M_FF_ThatchedStraw",
        wave=2,
        size=2048,
        rel_dir="assets/textures/custom/thatched_straw",
        stem="T_FF_ThatchedStraw",
        prompt=(
            "dense weathered medieval thatched roof reeds and bundled dried golden-brown straw, "
            "strictly vertical tightly packed reed fibers arranged in overlapping horizontal roof courses, "
            "natural organic dry thatch depth and subtle weathering, photorealistic Quixel Megascans thatch"
        ),
        negative_extra="chevron, V-shape, diagonal straw, herringbone, cartoon waves, painted scallops, blurry streaks, bright neon yellow, grass lawn",
        seed=20287,
        metallic_mode="dielectric",
        roughness_range=(0.72, 0.95),
        target_luma=0.39,
        luma_strength=0.30,
        tint_rgb=(0.48, 0.37, 0.20),
        tint_strength=0.15,
        equalize_lighting=0.50,
        heal_seams=True,
        notes="Customizer Tar/FICSIT Roof replacement + 11 mesh slots",
    ),
    MaterialSpec(
        name="M_FF_SlateShingles",
        wave=2,
        size=2048,
        rel_dir="assets/textures/custom/hub_arch",
        stem="T_FF_SlateShingles",
        prompt=(
            "weathered dark blue-grey cleft medieval slate roof shingles in neat staggered horizontal courses, "
            "natural split stone cleavage grain, slightly chipped lower edges, subtle pale lichen dust, "
            "photorealistic Quixel Megascans historic slate roof tiles"
        ),
        negative_extra="red clay tiles, diagonal perspective, flat digital rectangles, smooth plastic",
        seed=20305,
        metallic_mode="dielectric",
        roughness_range=(0.56, 0.88),
        target_luma=0.25,
        luma_strength=0.35,
        tint_rgb=(0.23, 0.25, 0.28),
        tint_strength=0.18,
        equalize_lighting=0.45,
        notes="Customizer Roof + HUB lodge roof",
    ),
    MaterialSpec(
        name="M_FF_CobbleFoundation",
        wave=2,
        size=2048,
        rel_dir="assets/textures/custom/cobble_foundation",
        stem="T_FF_CobbleFoundation",
        prompt=(
            "worn medieval courtyard cobblestone stone pavement, organic interlocking rounded granite and limestone "
            "cobblestones of varied natural shapes and sizes in warm grey-tan stone tones, recessed earthen mortar "
            "joints with sparse dry moss flecks, completely continuous irregular stone road surface, "
            "photorealistic Quixel Megascans historic cobblestone"
        ),
        negative_extra="straight line, grid seam, border row, tiny pinched stones, uniform square grid, cookies, plastic, wet puddles, grass carpet, perspective",
        seed=20489,
        metallic_mode="dielectric",
        roughness_range=(0.55, 0.90),
        target_luma=0.45,
        luma_strength=0.30,
        tint_rgb=(0.49, 0.44, 0.36),
        tint_strength=0.15,
        equalize_lighting=0.55,
        heal_seams=True,
        notes="Customizer Asphalt Foundation replacement + 9 mesh slots",
    ),
    MaterialSpec(
        name="M_FF_DressedStoneFoundation",
        wave=2,
        size=2048,
        rel_dir="assets/textures/custom/dressed_stone_foundation",
        stem="T_FF_DressedStoneFoundation",
        prompt=(
            "medieval castle dressed limestone ashlar floor flagstones, hand-chiseled rectangular stone slabs "
            "in interlocking staggered ashlar paving bond, weathered warm grey-buff stone grain with subtly worn "
            "edges and tight recessed mortar, uniform continuous stone floor pavement, "
            "photorealistic Quixel Megascans stone flagstones"
        ),
        negative_extra="border seam, cut stones, dark brown patches, shiny bathroom tile, dark black lines, digital grid, bright white marble, diagonal",
        seed=20591,
        metallic_mode="dielectric",
        roughness_range=(0.52, 0.88),
        target_luma=0.46,
        luma_strength=0.30,
        tint_rgb=(0.48, 0.45, 0.40),
        tint_strength=0.15,
        equalize_lighting=0.55,
        heal_seams=True,
        notes="Customizer Concrete Foundation replacement + 12 mesh slots",
    ),
    MaterialSpec(
        name="M_FF_DressedStoneWall",
        wave=2,
        size=2048,
        rel_dir="assets/textures/custom/dressed_stone_wall",
        stem="T_FF_DressedStoneWall",
        prompt=(
            "horizontal coursed medieval fortress dressed ashlar stone wall masonry, strictly horizontal stone courses "
            "with staggered vertical mortar joints, chiseled warm grey limestone blocks with subtle tool marks and "
            "age weathering, photorealistic Quixel Megascans castle stone wall"
        ),
        negative_extra="door, window, arch, gate, keyhole, vertical seam, diagonal courses, vertical bricks, crooked blocks, crumbling rubble, holes, ivy",
        seed=20693,
        metallic_mode="dielectric",
        roughness_range=(0.54, 0.90),
        target_luma=0.42,
        luma_strength=0.30,
        tint_rgb=(0.44, 0.42, 0.37),
        tint_strength=0.15,
        equalize_lighting=0.55,
        heal_seams=True,
        notes="Customizer Concrete Wall + Ramp1m..8m MIs + 20 mesh slots",
    ),
    MaterialSpec(
        name="M_FF_RivetedIronDeck",
        wave=2,
        size=2048,
        rel_dir="assets/textures/custom/riveted_iron_deck",
        stem="T_FF_RivetedIronDeck",
        prompt=(
            "heavy medieval-steampunk riveted forged dark iron industrial floor decking plates, square bolted steel "
            "panels with subtle raised diamond grip tread, forged iron dome rivets along panel borders, worn dark "
            "gunmetal patina and scuffed foot traffic edges, photorealistic Quixel Megascans iron floor plating"
        ),
        negative_extra="bright chrome, neon, rust holes, diagonal perspective, blurry plastic, wooden planks",
        seed=20713,
        metallic_mode="metal_pure",
        metal_base=0.86,
        roughness_range=(0.38, 0.76),
        target_luma=0.28,
        luma_strength=0.40,
        tint_rgb=(0.30, 0.28, 0.27),
        tint_strength=0.18,
        equalize_lighting=0.50,
        notes="Customizer Grip Metal Foundation replacement",
    ),
    MaterialSpec(
        name="M_FF_IronBastionWall",
        wave=2,
        size=2048,
        rel_dir="assets/textures/custom/iron_bastion_wall",
        stem="T_FF_IronBastionWall",
        prompt=(
            "fortified medieval dark forged iron bastion armor wall plates in horizontal staggered courses, "
            "heavy hammered gunmetal-brown iron slabs secured with rows of forged iron rivets along seams, "
            "subtle foundry soot and light edge wear, photorealistic Quixel Megascans riveted iron armor wall"
        ),
        negative_extra="door, window, latch, keyhole, hinge, gate, stone bricks, wood, bright silver, heavy orange rust, diagonal perspective",
        seed=20815,
        metallic_mode="metal_pure",
        metal_base=0.85,
        roughness_range=(0.38, 0.76),
        target_luma=0.25,
        luma_strength=0.40,
        tint_rgb=(0.27, 0.24, 0.22),
        tint_strength=0.18,
        equalize_lighting=0.50,
        notes="Customizer Steel Wall replacement",
    ),
    MaterialSpec(
        name="M_FF_LimePlaster",
        wave=2,
        size=2048,
        rel_dir="assets/textures/custom/hub_arch",
        stem="T_FF_LimePlaster",
        prompt=(
            "aged medieval hand-troweled warm cream-ivory lime stucco wattle-and-daub wall plaster, "
            "subtle organic trowel arcs, fine mineral sand aggregate micro-pitting, soft hairline age patina, "
            "photorealistic Quixel Megascans historic plaster wall"
        ),
        negative_extra="door, window, wood beams, exposed brick holes, cracks, tiles, grid, seams, stark white, heavy brown stains",
        seed=20917,
        metallic_mode="dielectric",
        roughness_range=(0.72, 0.94),
        target_luma=0.75,
        luma_strength=0.35,
        tint_rgb=(0.80, 0.76, 0.67),
        tint_strength=0.18,
        equalize_lighting=0.60,
        notes="HUB half-timber plaster walls",
    ),
    # =========================================================================
    # WAVE 3 — Fabrics & Secondary Organic Surfaces (1024x1024)
    # =========================================================================
    MaterialSpec(
        name="M_FF_SailCanvas",
        wave=3,
        size=1024,
        rel_dir="assets/textures/custom/sail_canvas",
        stem="T_FF_SailCanvas",
        prompt=(
            "continuous heavy woven unbleached medieval flax linen sailcloth canvas fabric macro closeup, crisp coarse "
            "plain-weave thread texture in warm natural oat-cream tone, subtle organic hemp fiber slubs, "
            "photorealistic Quixel Megascans maritime canvas textile"
        ),
        negative_extra="grid, squares, tiles, seams, flat solid beige, plastic, wrinkles, folds, drapes, bright white, patterns",
        seed=30101,
        metallic_mode="dielectric",
        roughness_range=(0.76, 0.96),
        target_luma=0.69,
        luma_strength=0.30,
        tint_rgb=(0.75, 0.71, 0.56),
        tint_strength=0.20,
        equalize_lighting=0.55,
        notes="19 mesh slots (windmills, awnings, sails)",
    ),
    MaterialSpec(
        name="M_FF_GoldenStraw",
        wave=3,
        size=1024,
        rel_dir="assets/textures/custom/golden_straw",
        stem="T_FF_GoldenStraw",
        prompt=(
            "natural densely layered dried golden wheat straw and harvested meadow hay bed, "
            "interlocking crisp hollow wheat stalks in warm golden-ochre tones, natural shadows in crevices, "
            "photorealistic Quixel Megascans golden straw surface"
        ),
        negative_extra="cartoon yellow lines, flat paint, green grass, dirt mud, flowers",
        seed=30203,
        metallic_mode="dielectric",
        roughness_range=(0.70, 0.94),
        target_luma=0.58,
        luma_strength=0.30,
        tint_rgb=(0.74, 0.58, 0.24),
        tint_strength=0.18,
        equalize_lighting=0.45,
        notes="Hay bales, farm props, biofuel beds",
    ),
    MaterialSpec(
        name="M_FF_Cloth_ArcaneIndigo",
        wave=3,
        size=1024,
        rel_dir="assets/textures/custom/cloth_arcane_indigo",
        stem="T_FF_Cloth_ArcaneIndigo",
        source_manifest="assets/packs/manifests/ue_import_manifest_pioneer_phase2.json",
        prompt=(
            "continuous heavy medieval woven deep royal indigo-navy wool-linen robe cloth macro closeup, "
            "even uniform crisp diagonal twill weave threads from edge to edge, subtle natural textile fiber grain, "
            "photorealistic Quixel Megascans dark indigo wool fabric"
        ),
        negative_extra="border, edge line, seam line, grid lines, squares, patches, seams, tiles, folds, drapery, bright cyan, shiny satin, patterns, embroidery",
        seed=30377,
        metallic_mode="dielectric",
        roughness_range=(0.66, 0.90),
        target_luma=0.15,
        luma_strength=0.45,
        tint_rgb=(0.09, 0.14, 0.36),
        tint_strength=0.35,
        equalize_lighting=0.55,
        notes="Pioneer robe/helmet indigo fabric",
    ),
    MaterialSpec(
        name="M_FF_Cloth_CrimsonVelvet",
        wave=3,
        size=1024,
        rel_dir="assets/textures/custom/cloth_crimson_velvet",
        stem="T_FF_Cloth_CrimsonVelvet",
        source_manifest="assets/packs/manifests/ue_import_manifest_pioneer_phase2.json",
        prompt=(
            "rich medieval deep crimson burgundy woven velvet fabric, soft dense fine plush nap fiber texture, "
            "subtle brushed directional velvet pile variation, photorealistic Quixel Megascans royal crimson cloth"
        ),
        negative_extra="grid, squares, patches, seams, tiles, folds, creases, bright neon red, plastic, patterns, gold trim",
        seed=30407,
        metallic_mode="dielectric",
        roughness_range=(0.62, 0.90),
        target_luma=0.18,
        luma_strength=0.45,
        tint_rgb=(0.40, 0.07, 0.07),
        tint_strength=0.35,
        equalize_lighting=0.55,
        notes="Pioneer robe/cape crimson velvet",
    ),
    MaterialSpec(
        name="M_FF_Cloth_CharcoalWool",
        wave=3,
        size=1024,
        rel_dir="assets/textures/custom/cloth_charcoal_wool",
        stem="T_FF_Cloth_CharcoalWool",
        source_manifest="assets/packs/manifests/ue_import_manifest_pioneer_phase2.json",
        prompt=(
            "coarse medieval dark charcoal-slate felted wool tunic fabric, tight rustic herringbone-twill wool weave, "
            "fine fuzzy natural woolen yarn texture, photorealistic Quixel Megascans dark wool textile"
        ),
        negative_extra="grid, squares, patches, seams, tiles, folds, drapery, bright grey, plastic, shiny, patterns",
        seed=30509,
        metallic_mode="dielectric",
        roughness_range=(0.76, 0.96),
        target_luma=0.16,
        luma_strength=0.45,
        tint_rgb=(0.15, 0.16, 0.18),
        tint_strength=0.30,
        saturation_scale=0.60,
        equalize_lighting=0.55,
        notes="Pioneer charcoal wool tunic/hood",
    ),
    MaterialSpec(
        name="M_FF_Cloth_CreamFur",
        wave=3,
        size=1024,
        rel_dir="assets/textures/custom/cloth_cream_fur",
        stem="T_FF_Cloth_CreamFur",
        source_manifest="assets/packs/manifests/ue_import_manifest_pioneer_phase2.json",
        prompt=(
            "uniform dense natural warm cream-ivory curly shearling lambskin wool fleece fabric macro closeup, "
            "even isotropic short curly sherpa wool tufts from edge to edge in warm oatmeal-ivory tone, "
            "photorealistic Quixel Megascans sherpa wool fleece"
        ),
        negative_extra="swirl, spiral, starburst, radial center, long fur, grid, squares, patches, seams, tiles, flat squares, animal face, stark blue-white, plastic, leather",
        seed=30677,
        metallic_mode="dielectric",
        roughness_range=(0.80, 0.98),
        target_luma=0.66,
        luma_strength=0.35,
        tint_rgb=(0.70, 0.65, 0.57),
        tint_strength=0.22,
        equalize_lighting=0.50,
        notes="Pioneer cloak collar & cuff fur trim",
    ),
    MaterialSpec(
        name="M_FF_Cloth_ForestWool",
        wave=3,
        size=1024,
        rel_dir="assets/textures/custom/cloth_forest_wool",
        stem="T_FF_Cloth_ForestWool",
        source_manifest="assets/packs/manifests/ue_import_manifest_pioneer_phase2.json",
        prompt=(
            "heavy medieval deep forest-pine green woven wool ranger cloak fabric, crisp textured woolen twill weave, "
            "subtle earthy heather thread variation, photorealistic Quixel Megascans dark green wool cloth"
        ),
        negative_extra="grid, squares, patches, seams, tiles, folds, drapery, neon lime green, grass, leaves, patterns",
        seed=30713,
        metallic_mode="dielectric",
        roughness_range=(0.74, 0.95),
        target_luma=0.17,
        luma_strength=0.45,
        tint_rgb=(0.12, 0.22, 0.12),
        tint_strength=0.35,
        equalize_lighting=0.55,
        notes="Pioneer ranger/apprentice forest wool",
    ),
    # =========================================================================
    # WAVE 4 — Auxiliary Swatch Base for Composite Atlases (Mithril Pipe Mk.2)
    # =========================================================================
    MaterialSpec(
        name="M_FF_MithrilBase",
        wave=4,
        size=1024,
        rel_dir="assets/textures/tatami_staging/mithrilbase/promoted",
        stem="T_FF_MithrilBase",
        prompt=(
            "flat evenly lit raw forged elven mithril silver-blue steel metal surface macro closeup, "
            "gleaming cool silvery-platinum hammered alloy metal with fine directional brushing and subtle "
            "hand-forged micro-grain, cool bright silver-steel with delicate sapphire-blue metallic luster, "
            "uniform unsegmented solid fantasy steel texture, photorealistic Quixel Megascans brushed silver steel"
        ),
        negative_extra="damascus, swirls, zebra, waves, stripes, patterns, wood, tan, brown, orange, balsa, planks, panels, plates, seams, rivets, bolts, grid, tiles, squares, rust, yellow, gold",
        seed=40177,
        metallic_mode="metal_pure",
        metal_base=0.95,
        roughness_range=(0.20, 0.38),
        target_luma=0.72,
        luma_strength=0.45,
        tint_rgb=(0.72, 0.80, 0.92),
        tint_strength=0.38,
        equalize_lighting=0.75,
        heal_seams=True,
        notes="Forged Mithril base swatch fed into tools/generate_t6_textures.py for MI_FF_MithrilPipe_Mk2",
    ),
]

MAT_BY_NAME = {m.name: m for m in MATERIALS}


def _slug(name: str) -> str:
    return name.replace("M_FF_", "").lower()


def _staging_dir(spec: MaterialSpec) -> Path:
    return STAGING_ROOT / _slug(spec.name)


def _load_rgb_f32(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0


def _load_gray_f32(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("L"), dtype=np.float32) / 255.0


def _save_rgb_u8(arr: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    u8 = np.clip(arr * 255.0, 0.0, 255.0).round().astype(np.uint8)
    Image.fromarray(u8, mode="RGB").save(path, optimize=True)


def _edge_wrap_diff(arr: np.ndarray) -> float:
    top_bot = float(np.abs(arr[0, :, :] - arr[-1, :, :]).mean())
    left_right = float(np.abs(arr[:, 0, :] - arr[:, -1, :]).mean())
    return round(0.5 * (top_bot + left_right), 4)


def _load_tatami_modules():
    if str(TATAMI_BASE_DIR) not in sys.path:
        sys.path.insert(0, str(TATAMI_BASE_DIR))
    import importlib.machinery
    import importlib.util
    import tatami_workflows

    loader = importlib.machinery.SourceFileLoader("tatami_cli_mod", str(TATAMI_BASE_DIR / "tatami-pbr"))
    spec_mod = importlib.util.spec_from_loader(loader.name, loader)
    assert spec_mod is not None
    tmod = importlib.util.module_from_spec(spec_mod)
    loader.exec_module(tmod)
    return tatami_workflows, tmod


def _heal_seam_sdxl(
    tmod: Any,
    tatami_workflows: Any,
    src_path: Path,
    healed_path: Path,
    prompt: str,
    neg: str,
    seed: int,
    stem_tag: str,
) -> None:
    """
    Roll a 1024x1024 SDXL source by (512, 512) so the old x=0/y=0 wrap boundaries sit
    dead-center, then run a masked SeamlessTiling SDXL img2img inpaint across a soft-feathered
    160px center cross so continuous unbroken geometry crosses the wrap boundary, then unroll.
    """
    arr = np.asarray(Image.open(src_path).convert("RGB"), dtype=np.uint8)
    h, w = arr.shape[:2]
    rolled = np.roll(arr, shift=(h // 2, w // 2), axis=(0, 1))
    rolled_path = healed_path.with_name(f"{healed_path.stem}_rolled.png")
    Image.fromarray(rolled, mode="RGB").save(rolled_path)

    # Build soft-feathered cross mask (white = inpaint over center horizontal & vertical wrap seams)
    yy = np.abs(np.arange(h, dtype=np.float32) - (h * 0.5))[:, None]
    xx = np.abs(np.arange(w, dtype=np.float32) - (w * 0.5))[None, :]
    # Inner 56px full inpaint, feathered smoothly out to 108px
    my = np.clip((108.0 - yy) / 52.0, 0.0, 1.0)
    mx = np.clip((108.0 - xx) / 52.0, 0.0, 1.0)
    my = my * my * (3.0 - 2.0 * my)
    mx = mx * mx * (3.0 - 2.0 * mx)
    mask = np.maximum(mx, my)
    mask_u8 = np.clip(mask * 255.0, 0.0, 255.0).round().astype(np.uint8)
    mask_path = healed_path.with_name(f"{healed_path.stem}_seam_mask.png")
    Image.fromarray(mask_u8, mode="L").save(mask_path)

    img_name = tmod.upload_image(COMFY_URL, rolled_path, f"heal_img_{stem_tag}")
    mask_name = tmod.upload_image(COMFY_URL, mask_path, f"heal_msk_{stem_tag}")

    full_prompt = tatami_workflows.T2I_PROMPT_PREFIX + prompt.strip()
    graph: dict[str, Any] = {
        "1": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": "juggernautXL_ragnarok_fp8_e4m3fn.safetensors"},
        },
        "2": {"class_type": "SeamlessTiling", "inputs": {"model": ["1", 0], "tile_x": True, "tile_y": True}},
        "3": {"class_type": "SeamlessTilingVAE", "inputs": {"vae": ["1", 2], "tile_x": True, "tile_y": True}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": full_prompt}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": neg}},
        "11": {"class_type": "LoadImage", "inputs": {"image": img_name}},
        "12": {"class_type": "LoadImageMask", "inputs": {"image": mask_name, "channel": "red"}},
        "13": {"class_type": "VAEEncode", "inputs": {"pixels": ["11", 0], "vae": ["3", 0]}},
        "14": {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["13", 0], "mask": ["12", 0]}},
        "7": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["2", 0],
                "positive": ["4", 0],
                "negative": ["5", 0],
                "latent_image": ["14", 0],
                "seed": int(seed + 7919),
                "steps": 26,
                "cfg": 6.0,
                "sampler_name": "dpmpp_2m",
                "scheduler": "karras",
                "denoise": 0.80,
            },
        },
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["3", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": f"tatami_pbr/{stem_tag}_healed"}},
    }
    print(f"[HEAL-SEAM] Running 50%-rolled cross-seam SDXL inpaint ({stem_tag})...")
    hist = tmod.submit_and_wait(COMFY_URL, graph, timeout=600)
    items = hist.get("outputs", {}).get("10", {}).get("images")
    if not items:
        raise RuntimeError(f"Seam-heal SDXL produced no image for {stem_tag}")
    healed_rolled = healed_path.with_name(f"{healed_path.stem}_healed_rolled.png")
    tmod.download_output_file(COMFY_URL, items[0], healed_rolled)
    # Unroll back by (-h//2, -w//2)
    h_arr = np.asarray(Image.open(healed_rolled).convert("RGB"), dtype=np.uint8)
    unrolled = np.roll(h_arr, shift=(-(h // 2), -(w // 2)), axis=(0, 1))
    Image.fromarray(unrolled, mode="RGB").save(healed_path)


def _crop_periodic_overscan(arr: np.ndarray, size: int, pad: int, blend: int = 64, is_normal: bool = False) -> np.ndarray:
    """
    Crop exact (size x size) center from a ((size+2*pad) x (size+2*pad)) Tatami output
    and cross-blend a `blend`-px periodic overlap strip on both X and Y wraps so opposite
    edges are mathematically continuous with zero RoPE border jump.
    """
    f = arr.astype(np.float32)
    # 1. Horizontal periodic overlap blend on the full height (including Y pad so corners match!)
    h_full = f.shape[0]
    w = size
    x_core = f[:, pad : pad + w].copy()
    left_pad = f[:, pad - blend : pad]
    right_pad = f[:, pad + w : pad + w + blend]
    # Weight ramp: at seam (x=0 or x=w), 0.5/0.5; at distance `blend` from seam, 1.0 core / 0.0 pad
    t = (np.arange(blend, dtype=np.float32) + 0.5) / float(blend)  # 0..1 away from seam
    w_pad = 0.5 * (0.5 * (1.0 + np.cos(np.pi * t)))  # 0.5 at seam -> 0.0 at blend
    if f.ndim == 3:
        w_pad_l = w_pad[None, :, None]
        w_pad_r = w_pad[::-1][None, :, None]
    else:
        w_pad_l = w_pad[None, :]
        w_pad_r = w_pad[::-1][None, :]
    x_core[:, :blend] = x_core[:, :blend] * (1.0 - w_pad_l) + right_pad * w_pad_l
    x_core[:, w - blend :] = x_core[:, w - blend :] * (1.0 - w_pad_r) + left_pad * w_pad_r

    # 2. Vertical periodic overlap blend on the X-blended strip
    y_core = x_core[pad : pad + size, :].copy()
    top_pad = x_core[pad - blend : pad, :]
    bot_pad = x_core[pad + size : pad + size + blend, :]
    if f.ndim == 3:
        w_pad_t = w_pad[:, None, None]
        w_pad_b = w_pad[::-1][:, None, None]
    else:
        w_pad_t = w_pad[:, None]
        w_pad_b = w_pad[::-1][:, None]
    y_core[:blend, :] = y_core[:blend, :] * (1.0 - w_pad_t) + bot_pad * w_pad_t
    y_core[size - blend :, :] = y_core[size - blend :, :] * (1.0 - w_pad_b) + top_pad * w_pad_b

    if is_normal and y_core.ndim == 3:
        n = (y_core / 255.0) * 2.0 - 1.0
        n[..., 2] = np.maximum(n[..., 2], 0.12)
        n /= np.sqrt(np.sum(n * n, axis=-1, keepdims=True) + 1e-8)
        y_core = np.clip((n * 0.5 + 0.5) * 255.0, 0.0, 255.0)

    return np.clip(y_core, 0.0, 255.0).round().astype(arr.dtype)


def _run_sdxl_1024_then_tatami(spec: MaterialSpec, raw_dir: Path, force: bool = False) -> dict[str, Any]:
    """
    Generate Stage 1 seamless source via SDXL at native 1024x1024 (with optional 50%-rolled
    cross-seam SDXL inpaint healing), then extract 5 seamless PBR maps at spec.size (1024 or 2048)
    via Comfy Tatami (using 128px periodic overscan + 64px periodic overlap blend when heal_seams=True).
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    bc_raw = raw_dir / f"{spec.stem}_BaseColor.png"
    n_raw = raw_dir / f"{spec.stem}_Normal.png"
    ao_raw = raw_dir / f"{spec.stem}_AO.png"
    r_raw = raw_dir / f"{spec.stem}_Roughness.png"
    src_raw = raw_dir / f"{spec.stem}_source.png"

    if not force and all(p.is_file() for p in (bc_raw, n_raw, ao_raw, r_raw)):
        with Image.open(bc_raw) as im:
            if im.size == (spec.size, spec.size):
                print(f"[SKIP-RAW] {spec.name} raw Tatami outputs already present at {spec.size}px")
                return {"skipped": True, "size": spec.size}

    neg = (
        "perspective, angled view, horizon, sky, harsh directional shadow, spotlight, vignette, "
        "border, frame, watermark, text, logo, blurry, low resolution, depth of field"
    )
    if spec.negative_extra:
        neg = f"{neg}, {spec.negative_extra}"

    t0 = time.monotonic()
    if spec.size == 1024 and not spec.heal_seams:
        cmd = [
            str(TATAMI_CLI),
            "from-text",
            "--prompt",
            spec.prompt,
            "--negative-prompt",
            neg,
            "--name",
            spec.stem,
            "--out-dir",
            str(raw_dir),
            "--generator",
            "sdxl",
            "--size",
            "1024",
            "--steps",
            "28",
            "--seed",
            str(spec.seed),
            "--normal-format",
            "dx",
            "--seam-check",
            "--comfy-url",
            COMFY_URL,
            "--timeout",
            "900",
        ]
        print(f"[RUN 1024] {spec.name} (seed={spec.seed})...")
        subprocess.run(cmd, check=True)
        return {"skipped": False, "size": 1024, "elapsed_s": round(time.monotonic() - t0, 1)}

    tatami_workflows, tmod = _load_tatami_modules()

    if force or not src_raw.is_file():
        print(f"[RUN {spec.size} Stage 1/2] {spec.name}: SDXL seamless 1024px source (seed={spec.seed})...")
        t2i_graph = tatami_workflows.build_t2i_seamless_prompt(
            spec.prompt,
            f"ff_{_slug(spec.name)}",
            generator="sdxl",
            size=1024,
            seed=spec.seed,
            steps=28,
            negative_prompt=neg,
            tile_x=True,
            tile_y=True,
            seam_check=False,
            output_prefix_dir="tatami_pbr",
        )
        t2i_hist = tmod.submit_and_wait(COMFY_URL, t2i_graph, timeout=600)
        src_items = t2i_hist.get("outputs", {}).get("10", {}).get("images")
        if not src_items:
            raise RuntimeError(f"{spec.name}: Stage 1 SDXL produced no image")
        tmod.download_output_file(COMFY_URL, src_items[0], src_raw)

        if spec.heal_seams:
            healed_path = raw_dir / f"{spec.stem}_source_healed.png"
            _heal_seam_sdxl(tmod, tatami_workflows, src_raw, healed_path, spec.prompt, neg, spec.seed, f"ff_{_slug(spec.name)}")
            shutil.copy2(healed_path, src_raw)

        tmod.free_comfy_vram(COMFY_URL)

    if spec.heal_seams:
        pad = 128
        padded_size = spec.size + 2 * pad
        print(f"[RUN {spec.size} Stage 2/2] {spec.name}: Periodic-overscan Tatami ({padded_size}px -> {spec.size}px)...")
        with Image.open(src_raw) as im:
            base_arr = np.asarray(im.convert("RGB").resize((spec.size, spec.size), Image.Resampling.LANCZOS), dtype=np.uint8)
        padded_arr = np.pad(base_arr, ((pad, pad), (pad, pad), (0, 0)), mode="wrap")
        padded_in = raw_dir / f"{spec.stem}_padded_in.png"
        Image.fromarray(padded_arr, mode="RGB").save(padded_in)
        overscan_dir = raw_dir / "_overscan"
        overscan_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            str(TATAMI_CLI),
            "from-image",
            "--input",
            str(padded_in),
            "--name",
            spec.stem,
            "--out-dir",
            str(overscan_dir),
            "--no-tile",
            "--normal-format",
            "dx",
            "--comfy-url",
            COMFY_URL,
            "--timeout",
            "1500",
        ]
        subprocess.run(cmd, check=True)
        for label, is_n in (("BaseColor", False), ("Normal", True), ("AO", False), ("Roughness", False)):
            p_in = overscan_dir / f"{spec.stem}_{label}.png"
            with Image.open(p_in) as im:
                mode = im.mode
                arr = np.asarray(im)
            cropped = _crop_periodic_overscan(arr, spec.size, pad, blend=64, is_normal=is_n)
            Image.fromarray(cropped, mode=mode).save(raw_dir / f"{spec.stem}_{label}.png")
        tmod.write_seam_check_png(bc_raw, raw_dir / f"{spec.stem}_seam_check.png")
        return {"skipped": False, "size": spec.size, "elapsed_s": round(time.monotonic() - t0, 1)}

    print(f"[RUN 2048 Stage 2/2] {spec.name}: Comfy Tatami 5-map PBR extraction @ 2048px...")
    cmd = [
        str(TATAMI_CLI),
        "from-image",
        "--input",
        str(src_raw),
        "--name",
        spec.stem,
        "--out-dir",
        str(raw_dir),
        "--resize",
        "2048",
        "--normal-format",
        "dx",
        "--seam-check",
        "--comfy-url",
        COMFY_URL,
        "--timeout",
        "1200",
    ]
    subprocess.run(cmd, check=True)
    return {"skipped": False, "size": 2048, "elapsed_s": round(time.monotonic() - t0, 1)}


def calibrate_and_pack(spec: MaterialSpec) -> dict[str, Any]:
    """
    Post-process raw Tatami BaseColor, Normal (DX), AO, Roughness into UE5-ready
    calibrated BaseColor, NormalDX, and physically accurate ORM triplets.
    """
    sdir = _staging_dir(spec)
    raw_dir = sdir / "raw"
    cal_dir = sdir / "calibrated"
    cal_dir.mkdir(parents=True, exist_ok=True)

    bc = _load_rgb_f32(raw_dir / f"{spec.stem}_BaseColor.png")
    ndx = _load_rgb_f32(raw_dir / f"{spec.stem}_Normal.png")
    ao = _load_gray_f32(raw_dir / f"{spec.stem}_AO.png")
    rough = _load_gray_f32(raw_dir / f"{spec.stem}_Roughness.png")

    # Ensure all maps match target size
    if bc.shape[0] != spec.size or bc.shape[1] != spec.size:
        def _rs(path: Path, mode: str) -> np.ndarray:
            with Image.open(path) as im:
                im2 = im.convert(mode).resize((spec.size, spec.size), Image.Resampling.LANCZOS)
                return np.asarray(im2, dtype=np.float32) / 255.0

        bc = _rs(raw_dir / f"{spec.stem}_BaseColor.png", "RGB")
        ndx = _rs(raw_dir / f"{spec.stem}_Normal.png", "RGB")
        ao = _rs(raw_dir / f"{spec.stem}_AO.png", "L")
        rough = _rs(raw_dir / f"{spec.stem}_Roughness.png", "L")

    # 1. Gentle Albedo Saturation, Luminance & Palette Alignment (preserves micro-contrast)
    bc_cal = bc.copy()
    if spec.equalize_lighting > 0.0:
        # Periodic FFT low-pass illumination leveling eliminates broad light/dark bands across tile wraps
        luma_map = 0.2126 * bc_cal[..., 0] + 0.7152 * bc_cal[..., 1] + 0.0722 * bc_cal[..., 2]
        h, w = luma_map.shape
        fy = np.fft.fftfreq(h)[:, None]
        fx = np.fft.fftfreq(w)[None, :]
        # Keep only very low spatial frequencies (wavelength > ~1/3 tile)
        sigma_f = 2.2 / float(min(h, w))
        lp_mask = np.exp(-0.5 * ((fx * fx + fy * fy) / (sigma_f * sigma_f)))
        low_luma = np.real(np.fft.ifft2(np.fft.fft2(luma_map) * lp_mask)).astype(np.float32)
        mean_l = max(float(luma_map.mean()), 0.03)
        gain = np.clip(mean_l / np.maximum(low_luma, 0.04), 0.65, 1.55)
        gain_blend = 1.0 * (1.0 - spec.equalize_lighting) + gain * spec.equalize_lighting
        bc_cal = np.clip(bc_cal * gain_blend[..., None], 0.0, 1.0)

    if abs(spec.saturation_scale - 1.0) > 1e-3:
        luma = 0.2126 * bc_cal[..., 0] + 0.7152 * bc_cal[..., 1] + 0.0722 * bc_cal[..., 2]
        bc_cal = np.clip(luma[..., None] + (bc_cal - luma[..., None]) * spec.saturation_scale, 0.0, 1.0)

    if spec.target_luma is not None and spec.luma_strength > 0.0:
        cur_luma = float((0.2126 * bc_cal[..., 0] + 0.7152 * bc_cal[..., 1] + 0.0722 * bc_cal[..., 2]).mean())
        if cur_luma > 1e-4:
            desired = cur_luma * (1.0 - spec.luma_strength) + spec.target_luma * spec.luma_strength
            # Gamma-like power adjustment preserves highlights & dark crevices cleanly
            gamma = np.log(max(desired, 0.02)) / np.log(max(cur_luma, 0.02))
            gamma = float(np.clip(gamma, 0.45, 2.4))
            bc_cal = np.clip(np.power(np.maximum(bc_cal, 1e-5), gamma), 0.0, 1.0)

    if spec.tint_rgb is not None and spec.tint_strength > 0.0:
        cur_mean = np.maximum(bc_cal.mean(axis=(0, 1)), 0.03)
        tgt = np.array(spec.tint_rgb, dtype=np.float32)
        # Normalize target chroma relative to its luminance so we shift hue/warmth cleanly
        ratio = np.clip(tgt / cur_mean, 0.45, 2.2)
        blended_ratio = 1.0 * (1.0 - spec.tint_strength) + ratio * spec.tint_strength
        bc_cal = np.clip(bc_cal * blended_ratio[None, None, :], 0.0, 1.0)

    # 2. AO calibration (prevent unrealistically crushed black AO)
    ao_cal = np.clip(ao, 0.18, 1.0)

    # 3. Roughness calibration (map Tatami's relative roughness distribution into physical bounds)
    r_lo, r_hi = spec.roughness_range
    p5, p95 = float(np.percentile(rough, 5)), float(np.percentile(rough, 95))
    if p95 - p5 > 0.04:
        r_norm = np.clip((rough - p5) / (p95 - p5), 0.0, 1.0)
        # Blend 50% Tatami absolute roughness + 50% stretched range so Tatami's physical estimate dominates
        r_stretched = r_lo + r_norm * (r_hi - r_lo)
        r_abs_clamped = np.clip(rough, r_lo, r_hi)
        rough_cal = np.clip(0.55 * r_abs_clamped + 0.45 * r_stretched, r_lo, r_hi)
    else:
        rough_cal = np.clip(rough, r_lo, r_hi)

    # 4. Metallic channel derivation
    if spec.metallic_mode == "dielectric":
        metal = np.zeros_like(ao_cal, dtype=np.float32)
    elif spec.metallic_mode == "metal_pure":
        # Raised clean forged metal = metal_base; deep dark crevices/grime slightly reduced
        crevice_factor = np.clip((ao_cal - 0.30) / 0.55, 0.0, 1.0)
        grime_penalty = np.clip((rough_cal - 0.72) / 0.28, 0.0, 1.0) * 0.25
        metal = np.clip(spec.metal_base * (0.72 + 0.28 * crevice_factor) - grime_penalty, 0.50, 0.98)
    elif spec.metallic_mode == "patina_copper":
        # Detect verdigris green-cyan oxidation from delit BaseColor
        # Bare copper has R > G > B; oxidized verdigris has G >= R or elevated G+B relative to R
        r_c, g_c, b_c = bc_cal[..., 0], bc_cal[..., 1], bc_cal[..., 2]
        green_excess = np.clip((g_c - r_c * 0.88) / 0.22, 0.0, 1.0)
        cyan_excess = np.clip((0.5 * (g_c + b_c) - r_c * 0.82) / 0.24, 0.0, 1.0)
        patina_mask = np.clip(np.maximum(green_excess, cyan_excess), 0.0, 1.0)
        # Smooth metallic transition: bare copper ~0.92, chalky verdigris ~0.10
        metal = np.clip(spec.metal_base * (1.0 - 0.88 * patina_mask) * (0.85 + 0.15 * ao_cal), 0.06, 0.96)
        # Oxidized verdigris is physically rougher (chalky carbonate crust)
        rough_cal = np.clip(np.maximum(rough_cal, 0.74 * patina_mask + 0.26 * (1.0 - patina_mask)), r_lo, 0.94)
    else:
        raise ValueError(f"Unknown metallic_mode: {spec.metallic_mode}")

    # 5. Re-normalize NormalDX to strict unit length
    n_vec = ndx * 2.0 - 1.0
    n_vec[..., 2] = np.maximum(n_vec[..., 2], 0.12)
    n_len = np.sqrt(np.sum(n_vec * n_vec, axis=-1, keepdims=True) + 1e-8)
    ndx_cal = np.clip((n_vec / n_len) * 0.5 + 0.5, 0.0, 1.0)

    orm = np.stack([ao_cal, rough_cal, metal], axis=-1)

    bc_out = cal_dir / f"{spec.stem}_BaseColor.png"
    n_out = cal_dir / f"{spec.stem}_NormalDX.png"
    orm_out = cal_dir / f"{spec.stem}_ORM.png"
    _save_rgb_u8(bc_cal, bc_out)
    _save_rgb_u8(ndx_cal, n_out)
    _save_rgb_u8(orm, orm_out)

    stats = {
        "name": spec.name,
        "wave": spec.wave,
        "size": spec.size,
        "edge_diff_bc": _edge_wrap_diff(bc_cal),
        "edge_diff_n": _edge_wrap_diff(ndx_cal),
        "bc_mean": [round(float(x), 3) for x in bc_cal.mean(axis=(0, 1))],
        "ao_mean": round(float(ao_cal.mean()), 3),
        "rough_mean": round(float(rough_cal.mean()), 3),
        "metal_mean": round(float(metal.mean()), 3),
        "normal_z_mean": round(float(ndx_cal[..., 2].mean()), 3),
    }
    (sdir / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(
        f"[CAL] {spec.name:28s} | {spec.size}px | edge={stats['edge_diff_bc']:.4f} | "
        f"BC={stats['bc_mean']} | AO={stats['ao_mean']:.2f} R={stats['rough_mean']:.2f} M={stats['metal_mean']:.2f}"
    )
    return stats


def build_qa_sheet(specs: list[MaterialSpec], out_path: Path) -> Path:
    """
    Render a high-clarity QA contact sheet with 5 columns per material:
      [Old BaseColor] | [New Calibrated BC] | [2x2 Tiled New BC] | [New NormalDX] | [New ORM]
    """
    tile = 256
    header_h = 26
    cols = 5
    col_titles = ["OLD BaseColor", "NEW BaseColor", "NEW 2x2 Tiled", "NEW NormalDX", "NEW ORM (A/R/M)"]

    canvas_w = cols * tile
    canvas_h = 30 + len(specs) * (tile + header_h)
    canvas = Image.new("RGB", (canvas_w, canvas_h), (24, 26, 30))
    draw = ImageDraw.Draw(canvas)

    for c, title in enumerate(col_titles):
        draw.text((c * tile + 8, 8), title, fill=(230, 235, 245))

    for row_idx, spec in enumerate(specs):
        y0 = 30 + row_idx * (tile + header_h)
        sdir = _staging_dir(spec)
        cal_dir = sdir / "calibrated"
        stats_p = sdir / "stats.json"
        stats = json.loads(stats_p.read_text()) if stats_p.is_file() else {}

        old_dir = REPO_ROOT / (spec.old_rel_dir or spec.rel_dir)
        old_stem = spec.old_stem or spec.stem
        old_bc_p = old_dir / f"{old_stem}_BaseColor.png"
        # If already promoted, read from backup if available
        bkp_bc_p = BACKUP_ROOT / _slug(spec.name) / f"{old_stem}_BaseColor.png"
        if bkp_bc_p.is_file():
            old_bc_p = bkp_bc_p

        new_bc_p = cal_dir / f"{spec.stem}_BaseColor.png"
        new_n_p = cal_dir / f"{spec.stem}_NormalDX.png"
        new_orm_p = cal_dir / f"{spec.stem}_ORM.png"

        label = (
            f"{spec.name} (W{spec.wave}, {spec.size}px) | edge={stats.get('edge_diff_bc', '?')} | "
            f"R={stats.get('rough_mean', '?')} M={stats.get('metal_mean', '?')}"
        )
        draw.rectangle([0, y0, canvas_w, y0 + header_h], fill=(38, 42, 48))
        draw.text((8, y0 + 6), label, fill=(255, 224, 140))

        def _paste(p: Path, col: int) -> None:
            if p.is_file():
                with Image.open(p) as im:
                    im_r = im.convert("RGB").resize((tile, tile), Image.Resampling.LANCZOS)
                    canvas.paste(im_r, (col * tile, y0 + header_h))

        _paste(old_bc_p, 0)
        _paste(new_bc_p, 1)
        if new_bc_p.is_file():
            with Image.open(new_bc_p) as im:
                half = tile // 2
                sm = im.convert("RGB").resize((half, half), Image.Resampling.LANCZOS)
                tiled = Image.new("RGB", (tile, tile))
                for dy in (0, half):
                    for dx in (0, half):
                        tiled.paste(sm, (dx, dy))
                canvas.paste(tiled, (2 * tile, y0 + header_h))
        _paste(new_n_p, 3)
        _paste(new_orm_p, 4)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, optimize=True)
    print(f"[QA] Saved contact sheet -> {out_path} ({canvas.size[0]}x{canvas.size[1]})")
    return out_path


def promote_materials(specs: list[MaterialSpec]) -> None:
    """Back up current textures (if not already backed up) and promote calibrated Tatami triplets."""
    for spec in specs:
        cal_dir = _staging_dir(spec) / "calibrated"
        needed = [
            cal_dir / f"{spec.stem}_BaseColor.png",
            cal_dir / f"{spec.stem}_NormalDX.png",
            cal_dir / f"{spec.stem}_ORM.png",
        ]
        for p in needed:
            if not p.is_file():
                raise FileNotFoundError(f"Missing calibrated output for {spec.name}: {p}")

        # Backup existing files once
        bkp_dir = BACKUP_ROOT / _slug(spec.name)
        old_dir = REPO_ROOT / (spec.old_rel_dir or spec.rel_dir)
        old_stem = spec.old_stem or spec.stem
        if not bkp_dir.exists():
            bkp_dir.mkdir(parents=True, exist_ok=True)
            for suffix in ("BaseColor", "NormalDX", "ORM"):
                src_old = old_dir / f"{old_stem}_{suffix}.png"
                if src_old.is_file():
                    shutil.copy2(src_old, bkp_dir / src_old.name)

        dest_dir = REPO_ROOT / spec.rel_dir
        dest_dir.mkdir(parents=True, exist_ok=True)
        for p in needed:
            shutil.copy2(p, dest_dir / p.name)
        print(f"[PROMOTE] {spec.name:28s} -> {spec.rel_dir}/{spec.stem}_{{BaseColor,NormalDX,ORM}}.png")

    # Update M_FF_PatinaCopper in assets/packs/manifests/ue_import_manifest.json if promoted
    if any(s.name == "M_FF_PatinaCopper" for s in specs):
        main_manifest = REPO_ROOT / "assets/packs/manifests/ue_import_manifest.json"
        data = json.loads(main_manifest.read_text(encoding="utf-8"))
        changed = False
        for mat in data.get("materials", []):
            if mat.get("name") == "M_FF_PatinaCopper":
                mat["base_color"] = "assets/textures/custom/patina_copper/T_FF_PatinaCopper_BaseColor.png"
                mat["normal_dx"] = "assets/textures/custom/patina_copper/T_FF_PatinaCopper_NormalDX.png"
                mat["orm"] = "assets/textures/custom/patina_copper/T_FF_PatinaCopper_ORM.png"
                changed = True
                break
        if changed:
            main_manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            print(f"[MANIFEST] Updated M_FF_PatinaCopper texture paths in {main_manifest}")


def build_ue_reimport_manifest(specs: list[MaterialSpec], out_path: Path) -> Path:
    """
    Build a focused material-only UE5 import manifest preserving the exact anti_tiling
    and customization parameters from the authoritative main & pioneer_phase2 manifests.
    """
    main_m = json.loads((REPO_ROOT / "assets/packs/manifests/ue_import_manifest.json").read_text(encoding="utf-8"))
    cloth_m = json.loads(
        (REPO_ROOT / "assets/packs/manifests/ue_import_manifest_pioneer_phase2.json").read_text(encoding="utf-8")
    )
    lookup: dict[str, dict[str, Any]] = {}
    for src in (cloth_m, main_m):
        for mat in src.get("materials", []):
            lookup[mat["name"]] = mat

    reimport_mats = []
    for spec in specs:
        if spec.name not in lookup:
            raise KeyError(f"{spec.name} not found in source UE manifests")
        entry = dict(lookup[spec.name])
        entry["base_color"] = f"{spec.rel_dir}/{spec.stem}_BaseColor.png"
        entry["normal_dx"] = f"{spec.rel_dir}/{spec.stem}_NormalDX.png"
        entry["orm"] = f"{spec.rel_dir}/{spec.stem}_ORM.png"
        reimport_mats.append(entry)

    manifest = {
        "shared_macro_texture": main_m["shared_macro_texture"],
        "materials": reimport_mats,
        "derived_materials": [],
        "material_instances": [],
        "icons": [],
        "meshes": [],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"[UE-MANIFEST] Wrote {len(reimport_mats)} materials -> {out_path}")
    return out_path


def main() -> int:
    global COMFY_URL
    ap = argparse.ArgumentParser(description="Regenerate FantisFactory tiling PBR materials via Comfy Tatami.")
    ap.add_argument("--wave", choices=["1", "2", "3", "all"], help="Wave to process")
    ap.add_argument("--names", nargs="+", help="Specific material names (e.g. M_FF_Brass)")
    ap.add_argument("--force", action="store_true", help="Force re-generation even if raw files exist")
    ap.add_argument("--seed-offset", type=int, default=0, help="Add offset to material seeds (for rerolls)")
    ap.add_argument("--recalibrate-only", action="store_true", help="Skip ComfyUI; re-run calibration & QA sheet")
    ap.add_argument("--qa-out", type=Path, help="Custom QA contact sheet output path")
    ap.add_argument("--promote", action="store_true", help="Promote staged calibrated textures into assets/textures/")
    ap.add_argument("--build-ue-manifest", action="store_true", help="Write build/manifest_tatami_materials_reimport.json")
    ap.add_argument("--comfy-url", default=COMFY_URL, help=f"ComfyUI REST API base URL (default: {COMFY_URL})")
    args = ap.parse_args()

    COMFY_URL = args.comfy_url.rstrip("/")

    if args.names:
        specs = [MAT_BY_NAME[n] for n in args.names]
    elif args.wave:
        if args.wave == "all":
            specs = list(MATERIALS)
        else:
            w = int(args.wave)
            specs = [m for m in MATERIALS if m.wave == w]
    else:
        specs = list(MATERIALS)

    if args.seed_offset:
        specs = [
            MaterialSpec(**{**s.__dict__, "seed": s.seed + args.seed_offset})
            for s in specs
        ]

    if not args.recalibrate_only and not args.promote:
        for spec in specs:
            _run_sdxl_1024_then_tatami(spec, _staging_dir(spec) / "raw", force=args.force)
            calibrate_and_pack(spec)
    elif args.recalibrate_only:
        for spec in specs:
            calibrate_and_pack(spec)

    if not args.promote:
        qa_path = args.qa_out or (STAGING_ROOT / f"QA_wave_{args.wave or 'custom'}.png")
        build_qa_sheet(specs, qa_path)

    if args.promote:
        promote_materials(specs)
    if args.build_ue_manifest:
        build_ue_reimport_manifest(specs, REPO_ROOT / "build" / "manifest_tatami_materials_reimport.json")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
