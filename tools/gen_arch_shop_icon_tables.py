#!/usr/bin/env python3
"""
Generate verified C++ .inl icon mapping tables for:
  1. FantisArchVariantIcons.inl  — all 270 unpatched Build Menu Foundation/Ramp/QuarterPipe/
                                   Stair/Wall/Door/Sign descriptors
  2. FantisAwesomeShopIcons.inl  — all 87 non-Parts AWESOME Shop schematics (Customizer materials,
                                   Foundation/Wall/Roof/Architecture/Attachment/Light/Sign/
                                   Organization/Paint Finish/Vehicle packs)

Validates that 100% of referenced vanilla assets exist in tools/reference/sml/Content/
and 100% of referenced FantisFactory icon .uassets exist in FantisFactory/Content/.
"""

from __future__ import annotations

import glob
import os
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SML_CONTENT = REPO_ROOT / "tools" / "reference" / "sml" / "Content"
FF_CONTENT = REPO_ROOT / "FantisFactoryIcons" / "Content"

OUT_ARCH_INL = REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "FantisArchVariantIcons.inl"
OUT_SHOP_INL = REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "FantisAwesomeShopIcons.inl"


def verify_ff_icon(pkg_stem: str) -> tuple[str, str]:
    """Verify both _256.uasset and _512.uasset exist in FantisFactory/Content and return UE object paths."""
    assert pkg_stem.startswith("/FantisFactoryIcons/"), f"Bad icon stem: {pkg_stem}"
    rel = pkg_stem[len("/FantisFactoryIcons/"):]
    p256 = FF_CONTENT / f"{rel}_256.uasset"
    p512 = FF_CONTENT / f"{rel}_512.uasset"
    assert p256.exists(), f"Missing icon uasset: {p256}"
    assert p512.exists(), f"Missing icon uasset: {p512}"
    base = pkg_stem.rsplit("/", 1)[-1]
    return f"{pkg_stem}_256.{base}_256", f"{pkg_stem}_512.{base}_512"


def verify_vanilla_asset(game_obj_path: str) -> None:
    """Verify /Game/...Foo.Foo_C exists in tools/reference/sml/Content/."""
    pkg = game_obj_path.split(".")[0]
    assert pkg.startswith("/Game/"), f"Bad game path: {game_obj_path}"
    rel = pkg[len("/Game/"):]
    uasset = SML_CONTENT / f"{rel}.uasset"
    assert uasset.exists(), f"Missing vanilla uasset: {uasset}"


def _extract_height_tag(n: str, allowed: tuple[str, ...] = ("1m", "2m", "4m"), default: str = "4m") -> str:
    """Infer 1m / 2m / 4m / 8m height tag from a Satisfactory descriptor asset name."""
    if ("8x8" in n or "4x8" in n) and "8m" in allowed:
        return "8m"
    if ("8x1" in n or "4x1" in n) and "1m" in allowed:
        return "1m"
    if ("8x2" in n or "4x2" in n) and "2m" in allowed:
        return "2m"
    if ("8x4" in n or "4x4" in n) and "4m" in allowed:
        return "4m"
    return default


def classify_building_desc(rel_path: str, name: str) -> str | None:
    """Return FantisFactory icon pkg_stem (without _256/_512) for a Building/Sign descriptor."""
    n = name.lower()

    # Signs
    if "signpole" in n:
        return "/FantisFactoryIcons/Shop/Icons/T_Icon_SignPostHolder"
    if "standalonewidgetsign" in n:
        if "wide" in n or "billboard" in n:
            return "/FantisFactoryIcons/Shop/Icons/T_Icon_SignBillboardFrame"
        if "tiny" in n or "small" in n:
            return "/FantisFactoryIcons/Shop/Icons/T_Icon_SignLabelFrame"
        return "/FantisFactoryIcons/Shop/Icons/T_Icon_SignDisplayFrame"

    # Big Garage Doors
    if "biggaragedoor" in n:
        if "concrete" in n:
            return "/FantisFactoryIcons/Shop/Icons/T_Icon_Stone_CoachHouseGate_16x8"
        if "steel" in n:
            return "/FantisFactoryIcons/Shop/Icons/T_Icon_Iron_CoachHouseGate_16x8"
        return "/FantisFactoryIcons/Shop/Icons/T_Icon_CoachHouseGate_16x8"

    # Skip cheat green debug foundation
    if "cheat_green" in n:
        return None

    # Walls
    if rel_path.startswith("Building/Wall/"):
        if "wall_frame" in n:
            return "/FantisFactoryIcons/Shop/Icons/T_Icon_WallFrame_Iron"
        # Material family
        if "concrete" in n or "concretewallset" in rel_path.lower():
            mat = "Stone"
        elif "steel" in n or "steelwallset" in rel_path.lower():
            mat = "Iron"
        else:
            mat = "Timber"

        if "conveyor" in n:
            if "_01" in n:
                return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_WallConv1"
            if "_02" in n:
                return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_WallConv2"
            if "_03" in n:
                return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_WallConv3"
            # _04 is the central open conveyor gate wall
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_WallGate"
        if "gate" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_WallGate"
        if "fliptris" in n or "inverted" in n:
            ht = _extract_height_tag(n, ("1m", "2m", "4m", "8m"), "4m")
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_WallInvRamp_{ht}"
        if "tris" in n:
            ht = _extract_height_tag(n, ("1m", "2m", "4m", "8m"), "4m")
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_WallRamp_{ht}"
        if "corner" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_WallTiltedCorner"
        if "angular" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_WallTilted"
        if "8x1" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_Wall_1m"
        return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_WallRamp_4m"

    # Foundations & Ramps
    if rel_path.startswith(("Building/Foundation/", "Building/Ramp/")):
        rp_low = rel_path.lower()
        if "asphalt" in rp_low or "asphalt" in n:
            mat = "Cobble"
        elif "polished" in rp_low or "polished" in n:
            mat = "Marble"
        elif "concrete" in rp_low or "concrete" in n:
            mat = "Stone"
        elif "grip" in rp_low or "metal" in n or "grip" in n:
            mat = "Iron"
        else:
            mat = "Timber"

        ht = _extract_height_tag(n, ("1m", "2m", "4m"), "4m")

        # Shape classification (order matters!)
        if "stair_" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_Stairs_{ht}"
        if "quarterpipemiddleincorner" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_QuarterPipeInCorner"
        if "quarterpipemiddleoutcorner" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_QuarterPipeOutCorner"
        if "quarterpipemiddle" in n:
            # Satisfactory internally names Half Foundations "QuarterPipeMiddle"!
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_HalfFound_{ht}"
        if "downquarterpipeincorner" in n or "quarterpipecorner_03" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_QuarterPipeInCorner"
        if "downquarterpipeoutcorner" in n or "quarterpipecorner_04" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_QuarterPipeOutCorner"
        if "downquarterpipe" in n or "quarterpipe_02" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_DownQuarterPipe"
        if "quarterpipeincorner" in n or "quarterpipecorner_01" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_QuarterPipeInCorner"
        if "quarterpipeoutcorner" in n or "quarterpipecorner_02" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_QuarterPipeOutCorner"
        if "quarterpipe" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_QuarterPipe"
        if "inverted" in n and ("dcorner" in n or "corner_02" in n):
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_InvDownCorner_{ht}"
        if "inverted" in n and ("ucorner" in n or "corner_01" in n):
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_InvUpCorner_{ht}"
        if "inverted" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_InvRamp_{ht}"
        # Double Ramps: 8x1 = 2m, 8x2 / Desc_RampDouble = 4m, 8x4 / Desc_Ramp_8x8x8 = 8m
        if "rampdouble" in n or n == "desc_ramp_8x8x8":
            if "8x1" in n:
                dht = "2m"
            elif "8x4" in n or n == "desc_ramp_8x8x8":
                dht = "8m"
            else:
                dht = "4m"
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_DoubleRamp_{dht}"
        # Verified via en-US.json: Diagonal_8x*_01 = Down Corner, Diagonal_8x*_02 = Up Corner
        if "downcorner" in n or "diagonal_8x1_01" in n or "diagonal_8x2_01" in n or "diagonal_8x4_01" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_RampDownCorner_{ht}"
        if "upcorner" in n or "diagonal_" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_RampUpCorner_{ht}"
        if "concave" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_QuarterPipeInCorner"
        if "ramp" in n:
            return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_Ramp_{ht}"
        return f"/FantisFactoryIcons/Shop/Icons/T_Icon_{mat}_HalfFound_{ht}"

    return None


def generate_arch_variant_inl() -> int:
    src_existing = (
        (REPO_ROOT / "FantisFactory/Source/FantisFactory/Private/FantisVisualPatcher.cpp").read_text()
        + "\n"
        + (REPO_ROOT / "FantisFactory/Source/FantisFactory/Private/FantisProgressionContent.cpp").read_text()
    )

    candidates = (
        sorted(glob.glob(str(SML_CONTENT / "FactoryGame/Buildable/Building/**/Desc_*.uasset"), recursive=True))
        + sorted(glob.glob(str(SML_CONTENT / "FactoryGame/Buildable/Factory/SignDigital/Desc_*.uasset")))
        + sorted(glob.glob(str(SML_CONTENT / "FactoryGame/Buildable/Factory/SignPole/Desc_*.uasset")))
    )

    rows: list[tuple[str, str, str, str]] = []
    for p in candidates:
        name = Path(p).stem
        if name in src_existing:
            continue
        rel_buildable = str(Path(p).relative_to(SML_CONTENT / "FactoryGame/Buildable"))
        icon_stem = classify_building_desc(rel_buildable, name)
        if not icon_stem:
            continue
        rel_game = str(Path(p).relative_to(SML_CONTENT)).removesuffix(".uasset")
        desc_path = f"/Game/{rel_game}.{name}_C"
        verify_vanilla_asset(desc_path)
        s256, s512 = verify_ff_icon(icon_stem)
        rows.append((desc_path, s256, s512, name))

    lines = [
        "// Auto-generated by tools/gen_arch_shop_icon_tables.py — DO NOT HAND-EDIT.",
        f"// Maps all {len(rows)} unpatched Build Menu Foundation/Ramp/QuarterPipe/Stair/Wall/Door/Sign",
        "// descriptors to matching FantisFactory 3D Cycles PBR icons (Standard + High-Contrast support).",
        "",
        "#pragma once",
        "",
        "struct FArchVariantDescIconRule",
        "{",
        "\tconst TCHAR* DescPath;",
        "\tconst TCHAR* SmallIconPath;",
        "\tconst TCHAR* BigIconPath;",
        "\tconst TCHAR* Label;",
        "};",
        "",
        "static const FArchVariantDescIconRule kFantisArchVariantDescIcons[] = {",
    ]
    for desc_path, s256, s512, label in rows:
        lines.append(
            f'\t{{ TEXT("{desc_path}"), TEXT("{s256}"), TEXT("{s512}"), TEXT("{label}") }},'
        )
    lines.append("};")
    lines.append("")

    OUT_ARCH_INL.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Wrote {OUT_ARCH_INL.name} with {len(rows)} verified Build Menu descriptor icon rules.")
    return len(rows)


def generate_shop_icons_inl() -> int:
    # Complete mapping of ALL non-Parts, non-Statue AWESOME Shop schematics!
    shop_map: list[tuple[str, str, str]] = [
        # Customizer Material Packs (9)
        ("Customizer/ResourceSink_Customizer_Concrete_FoundationMaterial", "/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFoundation", "Shop_Mat_ConcreteFound"),
        ("Customizer/ResourceSink_Customizer_Asphalt_FoundationMaterial", "/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation", "Shop_Mat_AsphaltFound"),
        ("Customizer/ResourceSink_Customizer_GripMetal_FoundationMaterial", "/FantisFactoryIcons/Shop/Icons/T_Icon_IronDeckFoundation", "Shop_Mat_GripMetalFound"),
        ("Customizer/ResourceSink_Customizer_PolishedConcrete_FoundationMaterial", "/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation", "Shop_Mat_PolishedFound"),
        ("Customizer/ResourceSink_Customizer_ConcreteWallMaterial", "/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneWall", "Shop_Mat_ConcreteWall"),
        ("Customizer/ResourceSink_Customizer_SteelWallMaterial", "/FantisFactoryIcons/Shop/Icons/T_Icon_IronBastionWall", "Shop_Mat_SteelWall"),
        ("Customizer/ResourceSink_Customizer_GlassRoofMaterial", "/FantisFactoryIcons/Shop/Icons/T_Icon_ConservatoryRoof", "Shop_Mat_GlassRoof"),
        ("Customizer/ResourceSink_Customizer_SteelRoofMaterial", "/FantisFactoryIcons/Shop/Icons/T_Icon_CopperRoof", "Shop_Mat_SteelRoof"),
        ("Customizer/ResourceSink_Customizer_TarRoofMaterial", "/FantisFactoryIcons/Shop/Icons/T_Icon_ThatchRoof_2m", "Shop_Mat_TarRoof"),

        # Customizer Paint Finishes (5)
        ("Patterns/ResourceSink_CarbonSteel_PaintFinish", "/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_WroughtIron", "Shop_Finish_CarbonSteel"),
        ("Patterns/ResourceSink_Caterium_PaintFinish", "/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_SunGold", "Shop_Finish_Caterium"),
        ("Patterns/ResourceSink_Chrome_PaintFinish", "/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_Mithril", "Shop_Finish_Chrome"),
        ("Patterns/ResourceSink_Copper_PaintFinish", "/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_Copper", "Shop_Finish_Copper"),
        ("Patterns/ResourceSink_UnPainted_PaintFinish", "/FantisFactoryIcons/Shop/Icons/T_Icon_Finish_RawForged", "Shop_Finish_Unpainted"),

        # Customizer Foundation Patterns (8)
        ("Patterns/ResourceSink_Arrows_FoundationPatterns", "/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFoundation", "Shop_Pat_Arrows"),
        ("Patterns/ResourceSink_DotLines_FoundationPatterns", "/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation", "Shop_Pat_DotLines"),
        ("Patterns/ResourceSink_FullLines_FoundationPatterns", "/FantisFactoryIcons/Tier02/Icons/T_Icon_DressedStoneFoundation", "Shop_Pat_FullLines"),
        ("Patterns/ResourceSink_IconsFactory_FoundationPatterns", "/FantisFactoryIcons/Shop/Icons/T_Icon_IronDeckFoundation", "Shop_Pat_IconsFactory"),
        ("Patterns/ResourceSink_IconsTransport_FoundationPatterns", "/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation", "Shop_Pat_IconsTransport"),
        ("Patterns/ResourceSink_Number_FoundationPatterns", "/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation", "Shop_Pat_Number"),
        ("Patterns/ResourceSink_Pathways_FoundationPatterns", "/FantisFactoryIcons/Shop/Icons/T_Icon_CobbleFoundation", "Shop_Pat_Pathways"),
        ("Patterns/ResourceSink_Zones_FoundationPatterns", "/FantisFactoryIcons/Shop/Icons/T_Icon_MarbleFoundation", "Shop_Pat_Zones"),

        # Foundation & Ramp Packs (9)
        ("ResourceSink_FoundationExpansionPack", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_DoubleRamp", "Shop_FoundExpansion"),
        ("ResourceSink_HalfFoundations", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_HalfFound", "Shop_HalfFoundations"),
        ("ResourceSink_CurvedFoundationPack", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_QuarterPipe", "Shop_CurvedFoundations"),
        ("ResourceSink_QuarterPipeExtensions", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_QuarterPipeInCorner", "Shop_QuarterPipeExt"),
        ("ResourceSink_DiagonalRamps", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_RampUpCorner", "Shop_DiagonalRamps"),
        ("ResourceSink_InvertedRampPack", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_InvRamp", "Shop_InvertedRamps"),
        ("ResourceSink_InvertedCornerRamps", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_InvUpCorner", "Shop_InvertedCornerRamps"),
        ("ResourceSink_FoundationStairs", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_Stairs", "Shop_FoundationStairs"),
        ("ResourceSink_FrameworkFoundations", "/FantisFactoryIcons/Shop/Icons/T_Icon_FrameFoundation_4m", "Shop_FrameworkFoundations"),

        # Wall, Window, Door & Gate Packs (8)
        ("ResourceSink_ConveryWalls_Normal", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_WallConv3", "Shop_ConveyorWalls"),
        ("ResourceSink_DoorWalls_Normal", "/FantisFactoryIcons/Shop/Icons/T_Icon_DoorWall_Timber_Center", "Shop_DoorWalls"),
        ("ResourceSink_GateWalls", "/FantisFactoryIcons/Shop/Icons/T_Icon_AutomatedGate_8x4", "Shop_GateWalls"),
        ("ResourceSink_WindowedWalls", "/FantisFactoryIcons/Shop/Icons/T_Icon_Window_Timber_01", "Shop_WindowedWalls"),
        ("ResourceSink_FrameWindows", "/FantisFactoryIcons/Shop/Icons/T_Icon_WindowFrame_Full", "Shop_FrameWindows"),
        ("ResourceSink_Diagonal_Up_WallSet", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_WallRamp", "Shop_DiagUpWalls"),
        ("ResourceSink_Diagonal_Down_Wallset", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_WallInvRamp", "Shop_DiagDownWalls"),
        ("ResourceSink_Tilted_Walls", "/FantisFactoryIcons/Shop/Icons/T_Icon_Timber_WallTilted", "Shop_TiltedWalls"),

        # Roof Packs (2)
        ("ResourceSink_Roofs_Basic", "/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_2m", "Shop_RoofsBasic"),
        ("ResourceSink_Roofs_Corners", "/FantisFactoryIcons/Shop/Icons/T_Icon_TimberRoof_OutCorner_2m", "Shop_RoofsCorners"),

        # Architecture: Beams, Pillars, Walkways, Catwalks, Ladders, Fences & Barriers (14)
        ("ResourceSink_BeamSet", "/FantisFactoryIcons/Shop/Icons/T_Icon_Beam_Iron", "Shop_BeamSet"),
        ("ResourceSink_BeamSet2", "/FantisFactoryIcons/Shop/Icons/T_Icon_Beam_Timber", "Shop_BeamSet2"),
        ("ResourceSink_BeamSet_Cables", "/FantisFactoryIcons/Shop/Icons/T_Icon_Beam_IronChain", "Shop_BeamCables"),
        ("ResourceSink_ConcretePillarSet", "/FantisFactoryIcons/Shop/Icons/T_Icon_Pillar_Stone", "Shop_ConcretePillars"),
        ("ResourceSink_FoudationPillar", "/FantisFactoryIcons/Shop/Icons/T_Icon_Pillar_Iron", "Shop_FoundationPillars"),
        ("ResourceSink_FramePillarSet", "/FantisFactoryIcons/Shop/Icons/T_Icon_Pillar_Frame", "Shop_FramePillars"),
        ("ResourceSink_Walkways", "/FantisFactoryIcons/Tier02/Icons/T_Icon_Walkway_Straight", "Shop_Walkways"),
        ("ResourceSink_Catwalks", "/FantisFactoryIcons/Shop/Icons/T_Icon_IronCatwalk_Straight", "Shop_Catwalks"),
        ("ResourceSink_Ladders", "/FantisFactoryIcons/Tier02/Icons/T_Icon_Ladder", "Shop_Ladders"),
        ("ResourceSink_Fences", "/FantisFactoryIcons/Shop/Icons/T_Icon_Fence_WoodIron", "Shop_Fences"),
        ("ResourceSink_FactoryFence", "/FantisFactoryIcons/Shop/Icons/T_Icon_IronLatticeFence", "Shop_FactoryFence"),
        ("ResourceSink_FactoryRailing", "/FantisFactoryIcons/Shop/Icons/T_Icon_Railing_WroughtIron", "Shop_FactoryRailing"),
        ("ResourceSink_FactoryBarrier", "/FantisFactoryIcons/Shop/Icons/T_Icon_StoneRoadBarrier", "Shop_FactoryBarrier"),
        ("ResourceSink_FactoryBarrier2", "/FantisFactoryIcons/Shop/Icons/T_Icon_LowMasonryBarrier", "Shop_FactoryBarrier2"),

        # Logistics Attachments, Holes, Wall Power & Monitors (12)
        ("ResourceSink_ConveyorWallMount", "/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorWallMount", "Shop_ConvWallMount"),
        ("ResourceSink_ConveyorCeilingMount", "/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorCeilingMount", "Shop_ConvCeilingMount"),
        ("ResourceSink_ConveyorWallHole", "/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorWallHole", "Shop_ConvWallHole"),
        ("ResourceSink_ConveyorLiftHole", "/FantisFactoryIcons/Shop/Icons/T_Icon_LiftFloorHole", "Shop_ConvLiftHole"),
        ("ResourceSink_ConveyorMonitor", "/FantisFactoryIcons/Shop/Icons/T_Icon_ConveyorMonitor", "Shop_ConvMonitor"),
        ("ResourceSink_PipelineFloorHole", "/FantisFactoryIcons/Shop/Icons/T_Icon_PipeFloorHole", "Shop_PipeFloorHole"),
        ("ResourceSink_PipelineWallAttachments", "/FantisFactoryIcons/Shop/Icons/T_Icon_PipeWallSupport", "Shop_PipeWallAttach"),
        ("ResourceSink_HyperTubeFloorHole", "/FantisFactoryIcons/Shop/Icons/T_Icon_TubeFloorHole", "Shop_TubeFloorHole"),
        ("ResourceSink_HyperTubeWallAttachements", "/FantisFactoryIcons/Shop/Icons/T_Icon_TubeWallSupport", "Shop_TubeWallAttach"),
        ("ResourceSink_WallPowerPoles", "/FantisFactoryIcons/Shop/Icons/T_Icon_WallConduitSconce_Mk1", "Shop_WallPowerMk1"),
        ("ResourceSink_WallPowerPolesMK2", "/FantisFactoryIcons/Shop/Icons/T_Icon_WallConduitSconce_Mk2", "Shop_WallPowerMk2"),
        ("ResourceSink_WallPowerPolesMK3", "/FantisFactoryIcons/Shop/Icons/T_Icon_WallConduitSconce_Mk3", "Shop_WallPowerMk3"),

        # No-Indicator Pipes (2)
        ("ResourceSink_NoIndicator_PipelineMK1", "/FantisFactoryIcons/Tier03/Icons/T_Icon_CopperPipe_Mk1", "Shop_NoIndPipeMk1"),
        ("ResourceSink_NoIndicator_PipelineMK2", "/FantisFactoryIcons/Tier06/Icons/T_Icon_MithrilPipe_Mk2", "Shop_NoIndPipeMk2"),

        # Lighting (4)
        ("ResourceSink_CeilingLight", "/FantisFactoryIcons/Shop/Icons/T_Icon_HallChandelier", "Shop_CeilingLight"),
        ("ResourceSink_LightTower", "/FantisFactoryIcons/Shop/Icons/T_Icon_BeaconMast", "Shop_LightTower"),
        ("ResourceSink_StreetLight", "/FantisFactoryIcons/Shop/Icons/T_Icon_StreetLantern", "Shop_StreetLight"),
        ("ResourceSink_LightControlPanel", "/FantisFactoryIcons/Shop/Icons/T_Icon_LanternSwitchboard", "Shop_LightPanel"),

        # Signs (3)
        ("ResourceSink_DisplaySigns", "/FantisFactoryIcons/Shop/Icons/T_Icon_SignDisplayFrame", "Shop_DisplaySigns"),
        ("ResourceSink_BillboardSigns", "/FantisFactoryIcons/Shop/Icons/T_Icon_SignBillboardFrame", "Shop_BillboardSigns"),
        ("ResourceSink_LabelSigns", "/FantisFactoryIcons/Shop/Icons/T_Icon_SignLabelFrame", "Shop_LabelSigns"),

        # Organization, Storage Skins, Elevator, Ventilation & Boombox (6)
        ("ResourceSink_Boombox", "/FantisFactoryIcons/Shop/Icons/T_Icon_BardicBoombox", "Shop_Boombox"),
        ("ResourceSink_PersonnelElevator", "/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkElevator", "Shop_Elevator"),
        ("ResourceSink_StackableShelf", "/FantisFactoryIcons/Shop/Icons/T_Icon_WorkshopShelf", "Shop_Shelf"),
        ("ResourceSink_VentilationBundle", "/FantisFactoryIcons/Shop/Icons/T_Icon_IronLouvreGrate", "Shop_Ventilation"),
        ("ResourceSink_HazardBoxSkin", "/FantisFactoryIcons/Shop/Icons/T_Icon_AlchemistChest", "Shop_HazardBoxSkin"),
        ("ResourceSink_MedicalBoxSkin", "/FantisFactoryIcons/Shop/Icons/T_Icon_ApothecaryChest", "Shop_MedicalBoxSkin"),

        # Vehicles (5)
        ("ResourceSink_FactoryCart", "/FantisFactoryIcons/Shop/Icons/T_Icon_ClockworkAutomaton", "Shop_FactoryCartIcon"),
        ("ResourceSink_GoldenCart", "/FantisFactoryIcons/Shop/Icons/T_Icon_GildedAutomaton", "Shop_GoldenCartIcon"),
        ("ResourceSink_GoldenCart_Unlock", "/FantisFactoryIcons/Shop/Icons/T_Icon_GildedAutomaton", "Shop_GoldenCartUnlockIcon"),
        ("ResourceSink_CyberWagon", "/FantisFactoryIcons/Shop/Icons/T_Icon_GuildTimberWagon", "Shop_CyberWagonIcon"),
        ("ResourceSink_CyberWagon_Unlock", "/FantisFactoryIcons/Shop/Icons/T_Icon_GuildTimberWagon", "Shop_CyberWagonUnlockIcon"),
    ]

    lines = [
        "// Auto-generated by tools/gen_arch_shop_icon_tables.py — DO NOT HAND-EDIT.",
        f"// Maps all {len(shop_map)} non-Parts AWESOME Shop schematics (Customizer materials, finishes,",
        "// patterns, foundation/ramp/wall/roof/architecture/attachment/light/sign/vehicle packs)",
        "// to verified FantisFactory 512/256 icons.",
        "",
        "#pragma once",
        "",
        "struct FAwesomeShopIconSpec",
        "{",
        "\tconst TCHAR* SchematicPath;",
        "\tconst TCHAR* BigIconPath;",
        "\tconst TCHAR* SmallIconPath;",
        "\tconst TCHAR* Label;",
        "};",
        "",
        "static const FAwesomeShopIconSpec kFantisAwesomeShopIcons[] = {",
    ]
    for rel_schem, icon_stem, label in shop_map:
        short = rel_schem.rsplit("/", 1)[-1]
        schem_path = f"/Game/FactoryGame/Schematics/ResourceSink/{rel_schem}.{short}_C"
        verify_vanilla_asset(schem_path)
        s256, s512 = verify_ff_icon(icon_stem)
        lines.append(
            f'\t{{ TEXT("{schem_path}"), TEXT("{s512}"), TEXT("{s256}"), TEXT("{label}") }},'
        )
    lines.append("};")
    lines.append("")

    OUT_SHOP_INL.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Wrote {OUT_SHOP_INL.name} with {len(shop_map)} verified AWESOME Shop schematic icon rules.")
    return len(shop_map)


if __name__ == "__main__":
    n_arch = generate_arch_variant_inl()
    n_shop = generate_shop_icons_inl()
    print(f"[DONE] Total verified icon rules generated: {n_arch} Build Menu + {n_shop} AWESOME Shop = {n_arch + n_shop}")
