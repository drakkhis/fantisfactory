#!/usr/bin/env python3
"""Persist docs/customizer_material_sets.json and generate FantisCustomizerMaterialsGenerated.inl."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
AUDIT_TMP = Path("/tmp/audit_phase3_materials.json")
SETS_DOC_PATH = REPO_ROOT / "docs" / "customizer_material_sets.json"
OUT_INL_PATH = (
    REPO_ROOT
    / "FantisFactory"
    / "Source"
    / "FantisFactory"
    / "Private"
    / "FantisCustomizerMaterialsGenerated.inl"
)

INSET_SHARED_MESHES = {
    "SM_ConveyorHole_01",
    "SM_InsetDoorway_01",
    "SM_InsetGate_01",
    "SM_InsetWindow_8x4_01",
    "SM_InsetWindow_8x4_02",
    "SM_InsetWindow_8x4_03",
    "SM_InsetWindow_8x4_04",
}

EXCLUDED_CUSTOM_MESH_BUILDABLES = {
    "Build_BigGarageDoor_16x8_C",
    "Build_BigGarageDoor_16x8_Concrete_C",
    "Build_BigGarageDoor_16x8_Steel_C",
    "Build_Wall_Concrete_8x1_C",
}

LEGACY_EXTRA_BUILDABLES: dict[str, list[str]] = {
    "MaterialDesc_Foundation_Concrete": [
        "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_ConcreteConcaveRoundFoundation_8x1.Build_ConcreteConcaveRoundFoundation_8x1_C",
        "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Inverted_ConcreteFoundation_Convex_8x4.Build_Inverted_ConcreteFoundation_Convex_8x4_C",
    ],
    "MaterialDesc_Wall_Orange": [
        "/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Conveyor_8x4_04.Build_Wall_Conveyor_8x4_04_C",
        "/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Frame_01.Build_Wall_Frame_01_C",
        "/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_05.Build_Wall_Window_8x4_05_C",
        "/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_06.Build_Wall_Window_8x4_06_C",
        "/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_8x4_07.Build_Wall_Window_8x4_07_C",
        "/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_Thin_8x4_01.Build_Wall_Window_Thin_8x4_01_C",
        "/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_Thin_8x4_02.Build_Wall_Window_Thin_8x4_02_C",
    ],
    "MaterialDesc_Wall_Concrete": [
        "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_Curved_8x8.Build_Wall_Concrete_Tris_Curved_8x8_C",
        "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_Glass_8x8.Build_Wall_Concrete_Tris_Glass_8x8_C",
        "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Inverted_Concrete_Tris_Curved_8x8.Build_Wall_Inverted_Concrete_Tris_Curved_8x8_C",
    ],
    "MaterialDesc_Wall_Steel": [
        "/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Conveyor_8x4_04_Steel.Build_Wall_Conveyor_8x4_04_Steel_C",
    ],
}

LEGACY_EXTRA_MESHES: dict[str, list[str]] = {
    "MaterialDesc_Foundation_Concrete": [
        "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcaveConcreteFoundation_8x1_01.SM_ConcaveConcreteFoundation_8x1_01",
        "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Meshes/SM_ConcreteFoundation_Convex_8x4_01.SM_ConcreteFoundation_Convex_8x4_01",
    ],
    "MaterialDesc_Wall_Orange": [
        "/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Angular_8x4_Inwards.SM_WallSet_Orange_Angular_8x4_Inwards",
        "/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/SM_WallSet_Orange_Angular_8x8_Inwards.SM_WallSet_Orange_Angular_8x8_Inwards",
    ],
    "MaterialDesc_Wall_Concrete": [
        "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Angular_8x4_Inwards.SM_WallSet_Concrete_Angular_8x4_Inwards",
        "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/SM_WallSet_Concrete_Angular_8x8_Inwards.SM_WallSet_Concrete_Angular_8x8_Inwards",
    ],
}

SET_METADATA: dict[str, dict[str, Any]] = {
    "MaterialDesc_Foundation_Default": {
        "theme": "Timber-Framed",
        "mode": "material_override",
        "material_asset": "/FantisFactory/Materials/M_FF_TimberFoundation.M_FF_TimberFoundation",
        "patch_sm_slot0": True,
        "key": "TimberFicsitFoundations",
        "log_label": "TimberFoundations",
        "pred_enum": "TimberFoundation",
        "recipe": "Recipe_Material_Foundation_Default",
        "shop_schematic": None,
    },
    "MaterialDesc_Foundation_Concrete": {
        "theme": "Dressed Stone Masonry",
        "mode": "material_override",
        "material_asset": "/FantisFactory/Materials/M_FF_DressedStoneFoundation.M_FF_DressedStoneFoundation",
        "patch_sm_slot0": True,
        "key": "DressedStoneFoundations",
        "log_label": "DressedStoneFoundations",
        "pred_enum": "DressedStoneFoundation",
        "recipe": "Recipe_Material_Foundation_Concrete",
        "shop_schematic": "ResourceSink_Customizer_Concrete_FoundationMaterial",
    },
    "MaterialDesc_Foundation_Asphalt": {
        "theme": "Basalt Cobblestone",
        "mode": "material_override",
        "material_asset": "/FantisFactory/Materials/M_FF_CobbleFoundation.M_FF_CobbleFoundation",
        "patch_sm_slot0": False,
        "key": "BasaltCobbleFoundations",
        "log_label": "BasaltCobbleFoundations",
        "pred_enum": "BasaltCobbleFoundation",
        "recipe": "Recipe_Material_Foundation_Asphalt",
        "shop_schematic": "ResourceSink_Customizer_Asphalt_FoundationMaterial",
    },
    "MaterialDesc_Foundation_GripMetal": {
        "theme": "Riveted Iron Decking",
        "mode": "material_override",
        "material_asset": "/FantisFactory/Materials/M_FF_RivetedIronDeck.M_FF_RivetedIronDeck",
        "patch_sm_slot0": False,
        "key": "RivetedIronFoundations",
        "log_label": "RivetedIronFoundations",
        "pred_enum": "RivetedIronFoundation",
        "recipe": "Recipe_Material_Foundation_GripMetal",
        "shop_schematic": "ResourceSink_Customizer_GripMetal_FoundationMaterial",
    },
    "MaterialDesc_Foundation_PolishedConcrete": {
        "theme": "Burnished Marble Flagstone",
        "mode": "material_override",
        "material_asset": "/FantisFactory/Materials/M_FF_PolishedMarble.M_FF_PolishedMarble",
        "patch_sm_slot0": False,
        "key": "BurnishedMarbleFoundations",
        "log_label": "BurnishedMarbleFoundations",
        "pred_enum": "BurnishedMarbleFoundation",
        "recipe": "Recipe_Material_Foundation_PolishedConcrete",
        "shop_schematic": "ResourceSink_Customizer_PolishedConcrete_FoundationMaterial",
    },
    "MaterialDesc_Foundation_Glass": {
        "theme": "Leaded Crystal Skylight",
        "mode": "custom_mesh",
        "material_asset": "SM_FF_SkylightFoundation",
        "patch_sm_slot0": False,
        "recipe": None,
        "shop_schematic": None,
    },
    "MaterialDesc_Wall_Orange": {
        "theme": "Timber & Plaster",
        "mode": "material_override",
        "material_asset": "/FantisFactory/Materials/M_FF_TimberWall.M_FF_TimberWall",
        "patch_sm_slot0": True,
        "key": "TimberFicsitWalls",
        "log_label": "TimberWalls",
        "pred_enum": "TimberWall",
        "recipe": "Recipe_Material_Wall_Orange",
        "shop_schematic": None,
    },
    "MaterialDesc_Wall_Concrete": {
        "theme": "Dressed Stone Wall",
        "mode": "material_override",
        "material_asset": "/FantisFactory/Materials/M_FF_DressedStoneWall.M_FF_DressedStoneWall",
        "patch_sm_slot0": True,
        "key": "DressedStoneWalls",
        "log_label": "DressedStoneWalls",
        "pred_enum": "DressedStoneWall",
        "recipe": "Recipe_Material_Wall_Concrete",
        "shop_schematic": "ResourceSink_Customizer_ConcreteWallMaterial",
    },
    "MaterialDesc_Wall_Steel": {
        "theme": "Iron-Clad Bastion Wall",
        "mode": "material_override",
        "material_asset": "/FantisFactory/Materials/M_FF_IronBastionWall.M_FF_IronBastionWall",
        "patch_sm_slot0": True,
        "key": "IronBastionWalls",
        "log_label": "IronBastionWalls",
        "pred_enum": "IronBastionWall",
        "recipe": "Recipe_Material_Wall_Steel",
        "shop_schematic": "ResourceSink_Customizer_SteelWallMaterial",
    },
    "MaterialDesc_Wall_Glass": {
        "theme": "Leaded Casement Wall",
        "mode": "custom_mesh",
        "material_asset": "SM_FF_Window_Timber_01 (via Build_Wall_Window_8x4_01_C)",
        "patch_sm_slot0": False,
        "recipe": None,
        "shop_schematic": None,
    },
    "MaterialDesc_Roof_Ficsit": {
        "theme": "Timber & Slate Roof",
        "mode": "custom_mesh",
        "material_asset": "SM_FF_TimberRoof_* (fallback M_FF_SlateShingles)",
        "patch_sm_slot0": False,
        "recipe": "Recipe_Material_Roof_Ficsit",
        "shop_schematic": None,
    },
    "MaterialDesc_Roof_Tar": {
        "theme": "Thatched Straw Roof",
        "mode": "custom_mesh",
        "material_asset": "SM_FF_ThatchRoof_* (fallback M_FF_ThatchedStraw)",
        "patch_sm_slot0": False,
        "recipe": "Recipe_Material_Roof_Tar",
        "shop_schematic": "ResourceSink_Customizer_TarRoofMaterial",
    },
    "MaterialDesc_Roof_Metal": {
        "theme": "Patina Copper Roof",
        "mode": "material_override",
        "material_asset": "/FantisFactory/Materials/M_FF_PatinaCopperRoof.M_FF_PatinaCopperRoof",
        "patch_sm_slot0": True,
        "key": "PatinaCopperRoofs",
        "log_label": "PatinaCopperRoofs",
        "pred_enum": "PatinaCopperRoof",
        "recipe": "Recipe_Material_Roof_Metal",
        "shop_schematic": "ResourceSink_Customizer_SteelRoofMaterial",
    },
    "MaterialDesc_Roof_Glass": {
        "theme": "Leaded Conservatory Roof",
        "mode": "custom_mesh",
        "material_asset": "SM_FF_ConservatoryRoof_* (leaded iron/oak/brass + MI_GlassBuilding)",
        "patch_sm_slot0": False,
        "recipe": "Recipe_Material_Roof_Glass",
        "shop_schematic": "ResourceSink_Customizer_GlassRoofMaterial",
    },
}


def _short_name(ue_path: str) -> str:
    return ue_path.rsplit(".", 1)[-1]


def _load_or_build_doc() -> dict[str, Any]:
    if AUDIT_TMP.exists():
        raw = json.loads(AUDIT_TMP.read_text(encoding="utf-8"))
        # Compute mesh ownership across the 14 active MaterialDesc sets
        mesh_owners: dict[str, list[str]] = {}
        per_set_raw: dict[str, dict[str, Any]] = {}
        for m in raw["materials"]:
            mname = m["name"]
            if mname not in SET_METADATA:
                continue
            targets = sorted(
                {r["target_buildable"] for r in m["buildables"]}
                | set(LEGACY_EXTRA_BUILDABLES.get(mname, []))
            )
            meshes = sorted(
                {x["sm"] for r in m["buildables"] for x in r["meshes"]}
                | set(LEGACY_EXTRA_MESHES.get(mname, []))
            )
            per_set_raw[mname] = {
                "class_path": m["class_path"],
                "vanilla_display_name": m["display_name"],
                "targets": targets,
                "meshes": meshes,
            }
            for sm in meshes:
                mesh_owners.setdefault(sm, []).append(mname)

        sets_out: dict[str, Any] = {}
        for mname, meta in SET_METADATA.items():
            sdata = per_set_raw[mname]
            targets = [
                tb for tb in sdata["targets"] if _short_name(tb) not in EXCLUDED_CUSTOM_MESH_BUILDABLES
            ]
            all_meshes = sdata["meshes"]
            exclusive_meshes: list[str] = []
            shared_meshes: list[str] = []
            for sm in all_meshes:
                sm_short = _short_name(sm)
                if sm_short in INSET_SHARED_MESHES:
                    shared_meshes.append(sm)
                    continue
                if mname == "MaterialDesc_Wall_Concrete" and sm_short == "SM_WallSetConcrete_8x1_01":
                    shared_meshes.append(sm)
                    continue
                if meta.get("patch_sm_slot0"):
                    # Primary owner of this mesh family (only exclude shared inset meshes)
                    exclusive_meshes.append(sm)
                else:
                    # Secondary finish sharing meshes via OverridenMaterials: only keep strictly unique meshes
                    if mesh_owners.get(sm) == [mname]:
                        exclusive_meshes.append(sm)
                    else:
                        shared_meshes.append(sm)

            sets_out[mname] = {
                "class_path": sdata["class_path"],
                "vanilla_display_name": sdata["vanilla_display_name"],
                "theme": meta["theme"],
                "mode": meta["mode"],
                "material_asset": meta["material_asset"],
                "patch_sm_slot0": bool(meta["patch_sm_slot0"]),
                "recipe": meta.get("recipe"),
                "shop_schematic": meta.get("shop_schematic"),
                "key": meta.get("key"),
                "log_label": meta.get("log_label"),
                "pred_enum": meta.get("pred_enum"),
                "buildable_count": len(targets),
                "exclusive_mesh_count": len(exclusive_meshes),
                "shared_mesh_count": len(shared_meshes),
                "buildables": targets,
                "exclusive_meshes": exclusive_meshes,
                "shared_meshes": shared_meshes,
            }

        doc = {
            "schema_version": 1,
            "total_sets": len(sets_out),
            "cbg_schematic_count": len(raw.get("cbg", [])),
            "sets": sets_out,
        }
        SETS_DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
        SETS_DOC_PATH.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        print(f"[OK] Wrote {SETS_DOC_PATH.relative_to(REPO_ROOT)} ({len(sets_out)} sets)")
        return doc

    if not SETS_DOC_PATH.exists():
        raise FileNotFoundError(f"Neither {AUDIT_TMP} nor {SETS_DOC_PATH} exists.")
    doc = json.loads(SETS_DOC_PATH.read_text(encoding="utf-8"))
    modified = False
    for mname, extras in LEGACY_EXTRA_BUILDABLES.items():
        s = doc.get("sets", {}).get(mname)
        if not s:
            continue
        merged = sorted(
            tb
            for tb in (set(s.get("buildables", [])) | set(extras))
            if _short_name(tb) not in EXCLUDED_CUSTOM_MESH_BUILDABLES
        )
        if merged != s.get("buildables", []):
            s["buildables"] = merged
            s["buildable_count"] = len(merged)
            modified = True
    if modified:
        SETS_DOC_PATH.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        print(f"[OK] Updated {SETS_DOC_PATH.relative_to(REPO_ROOT)} with LEGACY_EXTRA_BUILDABLES")
    return doc


def _emit_cpp_string_array(name: str, values: list[str]) -> list[str]:
    lines = [f"static const TCHAR* const {name}[] = {{"]
    for v in values:
        lines.append(f'\tTEXT("{v}"),')
    lines.append("};")
    return lines


def generate_inl(doc: dict[str, Any]) -> None:
    lines: list[str] = [
        "// Copyright FantisFactory. Auto-generated by tools/generate_customizer_material_rules.py — DO NOT EDIT BY HAND.",
        "// Source data: docs/customizer_material_sets.json",
        "",
        "enum class ECustomizerArchMeshPredId : uint8",
        "{",
        "\tTimberFoundation,",
        "\tDressedStoneFoundation,",
        "\tBasaltCobbleFoundation,",
        "\tRivetedIronFoundation,",
        "\tBurnishedMarbleFoundation,",
        "\tTimberWall,",
        "\tDressedStoneWall,",
        "\tIronBastionWall,",
        "\tPatinaCopperRoof,",
        "};",
        "",
        "struct FCustomizerArchMaterialSetSpec",
        "{",
        "\tconst TCHAR* KeyName;",
        "\tconst TCHAR* LogLabel;",
        "\tconst TCHAR* MaterialAssetPath;",
        "\tbool bPatchStaticMeshSlot0;",
        "\tECustomizerArchMeshPredId PredId;",
        "\tconst TCHAR* const* MeshPaths;",
        "\tint32 MeshCount;",
        "\tconst TCHAR* const* BuildClassPaths;",
        "\tint32 BuildClassCount;",
        "};",
        "",
    ]

    entries: list[str] = []
    for mname, s in doc["sets"].items():
        if s["mode"] != "material_override":
            continue
        key = s["key"]
        meshes: list[str] = s["exclusive_meshes"]
        builds: list[str] = s["buildables"]

        if meshes:
            mesh_arr = f"kCustomizer{key}Meshes"
            lines.extend(_emit_cpp_string_array(mesh_arr, meshes))
            mesh_ptr = mesh_arr
            mesh_cnt = f"UE_ARRAY_COUNT({mesh_arr})"
        else:
            mesh_ptr = "nullptr"
            mesh_cnt = "0"

        build_arr = f"kCustomizer{key}BuildClasses"
        lines.extend(_emit_cpp_string_array(build_arr, builds))
        lines.append("")

        patch_flag = "true" if s["patch_sm_slot0"] else "false"
        entries.append(
            f'\t{{ TEXT("{key}"), TEXT("{s["log_label"]}"), TEXT("{s["material_asset"]}"), '
            f'{patch_flag}, ECustomizerArchMeshPredId::{s["pred_enum"]}, '
            f'{mesh_ptr}, {mesh_cnt}, {build_arr}, UE_ARRAY_COUNT({build_arr}) }},'
        )

    lines.append("static const FCustomizerArchMaterialSetSpec kCustomizerArchMaterialSets[] = {")
    lines.extend(entries)
    lines.append("};")
    lines.append("")

    OUT_INL_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Generated {OUT_INL_PATH.relative_to(REPO_ROOT)} ({len(entries)} material-override sets)")


def main() -> int:
    doc = _load_or_build_doc()
    generate_inl(doc)
    for mname, s in doc["sets"].items():
        print(
            f"  {mname:40s} | mode={s['mode']:17s} | slot0={str(s['patch_sm_slot0']):5s} | "
            f"builds={s['buildable_count']:2d} | excl_meshes={s['exclusive_mesh_count']:2d} | shared_meshes={s['shared_mesh_count']:2d}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
