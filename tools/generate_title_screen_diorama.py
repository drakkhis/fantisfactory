#!/usr/bin/env python3
"""Extract mapped AFGBuildable transforms from Map_Menu_1_02.umap.json into FantisTitleScreenDiorama.inl."""

import json
from pathlib import Path

MENU_JSON = Path("/tmp/menu_dump/FactoryGame__Content__FactoryGame__Map__MenuScenes__Map_Menu_1_02.umap.json")
OUT_INL = Path("FantisFactory/Source/FantisFactory/Private/FantisTitleScreenDiorama.inl")

# CineCameraActor_1 in Map_Menu_1_02.umap (Pitch=18.16, Yaw=66.62, FOV=93.68)
CAM_X = 446.4059
CAM_Y = -174416.67
CAM_Z = 395.50705

# Map StaticMesh short name -> verified Build_*_C class path.
# SM_InsetWindow_8x4_02 is omitted because Build_Wall_Concrete_8x4_Window_01_C includes the window pane.
MESH_TO_CLASS = {
    "SM_WallSet_Concrete_Window_8x4_01": "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Window_01.Build_Wall_Concrete_8x4_Window_01_C",
    "SM_Foundation_Concrete_8x2": "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x2.Build_Foundation_Concrete_8x2_C",
    "SM_Foundation_Concrete_8x4": "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Foundation_Concrete_8x4.Build_Foundation_Concrete_8x4_C",
    "SM_WallSet_Concrete_8x4": "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4.Build_Wall_Concrete_8x4_C",
    "SM_SmallMiddleConcrete_01": "/Game/FactoryGame/Buildable/Building/Foundation/Build_PillarMiddle_Concrete.Build_PillarMiddle_Concrete_C",
    "SM_WallSet_Orange_8x4": "/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x4.Build_Wall_Orange_8x4_C",
    "SM_WallSet_Orange_8x1_01": "/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_8x1.Build_Wall_Orange_8x1_C",
    "SM_ConcreteQuarterPipeStraight_8x4": "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x4.Build_QuarterPipeMiddle_Concrete_8x4_C",
    "SM_ConcreteQuarterPipeStraight_8x1": "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeMiddle_Concrete_8x1.Build_QuarterPipeMiddle_Concrete_8x1_C",
    "SM_ConcreteQuarterPipe": "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipe_Concrete_8x4.Build_QuarterPipe_Concrete_8x4_C",
    "SM_ConcreteQuarterPipeMiddle_CornerOuter_8x4": "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_QuarterPipeOutCorner_Concrete_8x4.Build_QuarterPipeOutCorner_Concrete_8x4_C",
    "SM_Barrier_01": "/Game/FactoryGame/Buildable/Building/Fence/Build_Concrete_Barrier_01.Build_Concrete_Barrier_01_C",
    "SM_SmallDigitalSign_01": "/Game/FactoryGame/Buildable/Factory/SignDigital/Build_StandaloneWidgetSign_Small.Build_StandaloneWidgetSign_Small_C",
    "SM_WallSet_Concrete_Angular_8x8": "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Angular_8x8.Build_Wall_Concrete_Angular_8x8_C",
    "SM_WallSetConcrete_8x8_Tris": "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x8.Build_Wall_Concrete_Tris_8x8_C",
    "SM_WallSetConcrete_8x4_Tris": "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_Tris_8x4.Build_Wall_Concrete_Tris_8x4_C",
    "PipelineWallSupport_static": "/Game/FactoryGame/Buildable/Factory/PipelineSupportWall/Build_PipelineSupportWall.Build_PipelineSupportWall_C",
    "SM_Roof_Orange_04": "/Game/FactoryGame/Buildable/Building/Roof/Build_Roof_Orange_04.Build_Roof_Orange_04_C",
    "SM_TarpFence_01": "/Game/FactoryGame/Buildable/Building/TarpFence/Build_TarpFence.Build_TarpFence_C",
    "SM_LargeFan_01": "/Game/FactoryGame/Buildable/Building/Vent/Build_LargeFan.Build_LargeFan_C",
    "SM_ConcreteStair_8x4_01": "/Game/FactoryGame/Buildable/Building/Foundation/ConcreteSet/Build_Stair_Concrete_8x4.Build_Stair_Concrete_8x4_C",
    "StreetLight_static": "/Game/FactoryGame/Buildable/Factory/StreetLight/Build_StreetLight.Build_StreetLight_C",
    "SM_PipeJunction_T_01": "/Game/FactoryGame/Buildable/Factory/PipeJunction/Build_PipelineJunction_T.Build_PipelineJunction_T_C",
    "SM_Wall_Window_Thin_8x4_01": "/Game/FactoryGame/Buildable/Building/Wall/Build_Wall_Window_Thin_8x4_01.Build_Wall_Window_Thin_8x4_01_C",
    "GeneratorFuel_static": "/Game/FactoryGame/Buildable/Factory/GeneratorFuel/Build_GeneratorFuel.Build_GeneratorFuel_C",
    "SM_ConveyorWallHole": "/Game/FactoryGame/Buildable/Building/ConveyorHole/Build_ConveyorWallHole.Build_ConveyorWallHole_C",
    "SM_OilRefinery_01": "/Game/FactoryGame/Buildable/Factory/OilRefinery/Build_OilRefinery.Build_OilRefinery_C",
    "SM_StatusInd_01": "/Game/FactoryGame/Buildable/Factory/Pipeline/FlowIndicator/Build_PipelineFlowIndicator.Build_PipelineFlowIndicator_C",
    "RadarTower_static": "/Game/FactoryGame/Buildable/Factory/RadarTower/Build_RadarTower.Build_RadarTower_C",
    "SM_WallSet_Orange_Angular_8x4": "/Game/FactoryGame/Buildable/Building/Wall/FicsitWallSet/Build_Wall_Orange_Angular_8x4.Build_Wall_Orange_Angular_8x4_C",
    "SM_WallSet_Concrete_8x4_Corner": "/Game/FactoryGame/Buildable/Building/Wall/ConcreteWallSet/Build_Wall_Concrete_8x4_Corner_01.Build_Wall_Concrete_8x4_Corner_01_C",
}


def main() -> None:
    data = json.loads(MENU_JSON.read_text(encoding="utf-8"))
    classes: list[str] = []
    class_idx: dict[str, int] = {}
    entries: list[tuple[int, float, float, float, float, float, float]] = []

    for e in data:
        if e.get("Type") != "StaticMeshComponent":
            continue
        outer = e.get("Outer")
        oname = outer.get("ObjectName", "") if isinstance(outer, dict) else str(outer)
        if not oname.startswith("StaticMeshActor'"):
            continue
        props = e.get("Properties") or {}
        sm = props.get("StaticMesh")
        if not isinstance(sm, dict) or not sm.get("ObjectPath"):
            continue
        sm_name = sm["ObjectPath"].split("/")[-1].split(".")[0]
        cls = MESH_TO_CLASS.get(sm_name)
        if not cls:
            continue

        loc = props.get("RelativeLocation") or {}
        x = float(loc.get("X", 0.0))
        y = float(loc.get("Y", 0.0))
        z = float(loc.get("Z", 0.0))

        # Keep main factory cluster (exclude distant horizon props km away)
        if not (-15000.0 <= x <= 25000.0 and -190000.0 <= y <= -125000.0 and -5000.0 <= z <= 25000.0):
            continue

        rot = props.get("RelativeRotation") or {}
        pitch = float(rot.get("Pitch", 0.0))
        yaw = float(rot.get("Yaw", 0.0))
        roll = float(rot.get("Roll", 0.0))

        if cls not in class_idx:
            class_idx[cls] = len(classes)
            classes.append(cls)

        entries.append((
            class_idx[cls],
            x - CAM_X,
            y - CAM_Y,
            z - CAM_Z,
            pitch,
            yaw,
            roll,
        ))

    lines = [
        "// Auto-generated by tools/generate_title_screen_diorama.py from Map_Menu_1_02.umap",
        f"// Relative to CineCameraActor_1 ({CAM_X}, {CAM_Y}, {CAM_Z}); {len(entries)} buildables across {len(classes)} classes.",
        "",
        "struct FTitleDioramaItem",
        "{",
        "\tuint16 ClassIdx;",
        "\tfloat X, Y, Z;",
        "\tfloat Pitch, Yaw, Roll;",
        "};",
        "",
        "static const TCHAR* GTitleDioramaClasses[] =",
        "{",
    ]
    for c in classes:
        lines.append(f'\tTEXT("{c}"),')
    lines.extend([
        "};",
        "",
        "static const FTitleDioramaItem GTitleDioramaItems[] =",
        "{",
    ])
    for idx, x, y, z, p, yaw, r in entries:
        lines.append(f"\t{{ {idx}, {x:.2f}f, {y:.2f}f, {z:.2f}f, {p:.2f}f, {yaw:.2f}f, {r:.2f}f }},")
    lines.extend([
        "};",
        "",
    ])

    OUT_INL.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT_INL} ({len(entries)} items, {len(classes)} classes)")


if __name__ == "__main__":
    main()
