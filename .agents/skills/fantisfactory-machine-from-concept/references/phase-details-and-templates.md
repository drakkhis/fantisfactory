# Phase Details & Ready-to-Use Templates

Reference templates for **Phases 0, 4, 6, 7, and 9** when building one FantisFactory machine end-to-end.

---

## 1. Phase 0 — Headless UE5 SCS & Coordinate Probe Command

Generate the Blueprint-specific probe script with `--write-ue-probe` and run it read-only against `FactoryGame.uproject`:

```bash
.venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/inspect_target_machine.py \
  Build_SmelterMk1_C \
  --write-ue-probe /tmp/probe_target_machine.py

source tools/env.sh && "${UE_EDITOR_CMD}" "${UPROJECT}" \
  -DisablePlugins=LaserPointer \
  -unattended -nop4 -nosplash -NullRHI \
  -run=pythonscript -script=/tmp/probe_target_machine.py
```

Look closely at two things in the log output before writing any Blender script:
1. **`FGColoredInstanceMeshProxy` `relLoc` & `relRot`:**
   - Identity `(0,0,0) / (0,0,0)` -> `Actor (ax, ay, az) cm -> Blender (+ax/100, -ay/100, +az/100)`.
   - Non-identity (example `Build_SmelterMk1_C`: `relLoc=(0, -30, 0)`, `relRot=(P=0, Y=-180, R=0)`) -> solve the exact inverse transform!
2. **Every component's `parent=` in SCS:**
   - Components parented to `RootComponent` (`Input*`, `Output*`, `Pipe*`, `BP_ProductionIndicatorInstanced`) use **Actor space** (apply inverse `FGColoredInstanceMeshProxy` transform).
   - Components parented directly to `FGColoredInstanceMeshProxy` (commonly `PowerInput` / `PowerConnection`) are ALREADY in **mesh-local space**: ignore proxy offset/rotation and use `Blender m = (+mx/100, -my/100, +mz/100)`.

---

## 2. Phase 4 — Single-Machine Blender Assembly Script Template

Save per machine as `tools/models/build_<tier>_<machine_slug>.py` (example placeholder: `SM_FF_ArcaneSmelter` in `tier01`).

> **Critical UV Preservation Rule:** Do **NOT** call `mp.apply_box_uv()` after joining `LowMesh` (UltraTex unique UV0) with procedural port hoods/masts! Call `mp.apply_box_uv(part.data, ...)` on each **new procedural part before `join()`**, so the baked UltraTex UV0 stays untouched while shared trim (`M_FF_WroughtIron`, `M_FF_Brass`, `M_FF_PortVoid`) gets clean world-scale UVs.

```python
#!/usr/bin/env python3
"""Blender 5.3.0 Assembly, Port/Socket Integration, FBX Export & QA for SM_FF_<AssetName>."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

# --- Configure these per machine ---
TIER = "tierXX"
ASSET_NAME = "SM_FF_ExampleMachine"
MAT_NAME = "M_FF_ExampleMachine"
BAKED_BLEND = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo" / "example_machine_baked.blend"
REF_STATIC_GLB = REPO_ROOT / "assets" / "reference_models" / "raw_glbs" / "FactoryGame" / "Content" / "..."
TARGET_SIZE_M = (4.80, 9.00, 5.40)  # Verify against vanilla reference footprint!
MAX_TRIS = 28000  # 28k for intricate open-frame hero machines (25k shell + ~3k ports); 12k for simple boxy buildings; 5k props

OUT_BLEND = REPO_ROOT / "assets" / "blender" / TIER / f"{ASSET_NAME}.blend"
OUT_FBX = REPO_ROOT / "assets" / "exports" / TIER / f"{ASSET_NAME}.fbx"
VFX_BLEND = REPO_ROOT / "assets" / "blender" / TIER / f"{ASSET_NAME}_VfxSockets.blend"
VFX_FBX = REPO_ROOT / "assets" / "exports" / TIER / f"{ASSET_NAME}_VfxSockets.fbx"
ICON_256 = REPO_ROOT / "assets" / "exports" / TIER / "icons" / f"T_Icon_ExampleMachine_256.png"
ICON_512 = REPO_ROOT / "assets" / "exports" / TIER / "icons" / f"T_Icon_ExampleMachine_512.png"
QA_PNG = REPO_ROOT / "assets" / "qa_renders" / f"QA_{ASSET_NAME}.png"

STD_LIGHTS = [
    ("Studio_Key_Light", Vector((16.0, -18.0, 20.0)), 14000.0, 12.0),
    ("Studio_Fill_Light", Vector((-16.0, -12.0, 11.0)), 6500.0, 14.0),
    ("Studio_Rim_Light", Vector((-12.0, 16.0, 15.0)), 9000.0, 12.0),
]


def _actor_cm_to_blender(ax: float, ay: float, az: float) -> tuple[float, float, float]:
    """Adjust if FGColoredInstanceMeshProxy has non-identity RelativeLocation/RelativeRotation."""
    return (ax / 100.0, -ay / 100.0, az / 100.0)


def _mesh_local_cm_to_blender(mx: float, my: float, mz: float) -> tuple[float, float, float]:
    """For components parented directly to FGColoredInstanceMeshProxy (e.g. PowerConnection)."""
    return (mx / 100.0, -my / 100.0, mz / 100.0)


def _load_baked_hero(export_col: bpy.types.Collection) -> bpy.types.Object:
    with bpy.data.libraries.load(str(BAKED_BLEND), link=False) as (data_from, data_to):
        data_to.objects = [o for o in data_from.objects if o == "LowMesh"]
    if not data_to.objects or data_to.objects[0] is None:
        raise RuntimeError(f"LowMesh missing in {BAKED_BLEND}")
    hero = data_to.objects[0]
    toolkit._link_exclusively(hero, export_col)
    hero.name = f"{ASSET_NAME}_Shell"
    return hero


def _fit_to_target_bounds(obj: bpy.types.Object, target_xyz: tuple[float, float, float]) -> None:
    """Scale uniformly to fit target max footprint/height cleanly and seat bottom at Z = 0.0."""
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    bmin = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    bmax = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ext = bmax - bmin
    # Use uniform min-axis or XY-fit ratio so silhouette is never stretched
    scale = min(target_xyz[0] / max(ext.x, 1e-4), target_xyz[1] / max(ext.y, 1e-4), target_xyz[2] / max(ext.z, 1e-4))
    cx = (bmin.x + bmax.x) * 0.5
    cy = (bmin.y + bmax.y) * 0.5
    obj.matrix_world = (
        Matrix.Translation((0.0, 0.0, 0.0))
        @ Matrix.Diagonal((scale, scale, scale, 1.0))
        @ Matrix.Translation((-cx, -cy, -bmin.z))
        @ obj.matrix_world
    )
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def build() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mp.import_vanilla_ref(REF_STATIC_GLB, ref_col, prefix="REF_Vanilla_")

    t0_mats = mp.ensure_t0_materials()
    mat_iron = t0_mats["M_FF_WroughtIron"]
    mat_brass = t0_mats["M_FF_Brass"]
    mat_void = t0_mats["M_FF_PortVoid"]
    mat_ucx = bpy.data.materials.get("M_FF_RoughStone") or mat_iron

    # 1. Load UV0/UV1/Col-ready baked AI shell (material 0 = MAT_NAME)
    hero_shell = _load_baked_hero(export_col)
    _fit_to_target_bounds(hero_shell, TARGET_SIZE_M)

    # 2. Add exact procedural ports, PortVoids, power mast, and indicator bracket (Box-UV each part!)
    proc_parts: list[bpy.types.Object] = []
    # Example conveyor hood (1.88 m clear interior, Z sill 0.80 m .. lintel 1.98 m, >=10 cm overlap past port)
    # mp.add_port_void_plane(proc_parts, "In0_Void", (0.0, -3.10, 1.38), 1.88, 1.18, "Y", export_col, mat_void=mat_void)
    # Example pipe flange disc:
    # mp.add_pipe_port_void_disc(proc_parts, "Pipe0_Void", (0.0, 4.10, 1.60), 0.42, "Y", export_col, mat_void=mat_void)
    # Example power mast at _mesh_local_cm_to_blender(...) & indicator bracket at _actor_cm_to_blender(...)

    for p in proc_parts:
        if p.data.materials and p.data.materials[0] != mat_void:
            mp.apply_box_uv(p.data, texels_per_meter=0.55, strip_tag=True)
        else:
            # Ensure UVMap exists on void planes/discs too
            if not p.data.uv_layers:
                p.data.uv_layers.new(name="UVMap")

    # 3. Join AI shell + procedural hardware WITHOUT overwriting hero_shell UVMap!
    bpy.ops.object.select_all(action="DESELECT")
    hero_shell.select_set(True)
    for p in proc_parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = hero_shell
    bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = ASSET_NAME
    hero.data.name = ASSET_NAME
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Rebuild only UV1 Lightmap + WeightedNormal + white Col BYTE_COLOR (leave UVMap intact!)
    while len(hero.data.uv_layers) < 2:
        hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers[0].name = "UVMap"
    hero.data.uv_layers[1].name = "Lightmap"
    hero.data.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active_index = 0
    hero.data.uv_layers[0].active_render = True
    mp.apply_weighted_normals(hero)

    # Re-stamp white BYTE_COLOR Col across all joined corners (Customizer mask safety)
    col_attr = hero.data.color_attributes.get("Col") or hero.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    col_attr.data.foreach_set("color", [1.0] * (len(hero.data.loops) * 4))

    tri_count = sum(max(1, len(p.vertices) - 2) for p in hero.data.polygons)
    if tri_count > MAX_TRIS:
        raise RuntimeError(f"{ASSET_NAME} exceeded budget: {tri_count} > {MAX_TRIS} tris")

    # 4. UCX_* convex hull(s) & SOCKET_* empties (including foot_01..0N at Z=+1.00 m if factory legs exist)
    # ucx_boxes = [(f"UCX_{ASSET_NAME}_01", (0.0, 0.0, 2.7), (4.8, 9.0, 5.4))]
    # for ucx_name, ctr, sz in ucx_boxes:
    #     ucx = mp.create_part(ucx_name, mp.bm_box(ctr, sz), mat_ucx, export_col, bevel_width=0.0, smooth=False)
    #     ucx.display_type = "WIRE"
    #     ucx.hide_render = True
    # mp.add_socket_empties(export_col, [("foot_01", (x, y, 1.0)), ...])

    # 5. Frame icon camera + export .blend, .fbx, icons, and 3-angle QA sheet
    cam_loc = Vector((11.0, -11.5, 9.5))
    target = Vector((0.0, 0.0, 2.5))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam:
        cam.location = cam_loc
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in STD_LIGHTS:
        lo = bpy.data.objects.get(lname)
        if lo:
            lo.location = loc
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    OUT_BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
    if toolkit.cmd_validate_export(OUT_BLEND, OUT_FBX) != 0:
        raise RuntimeError(f"validate-export failed for {OUT_BLEND}")
    toolkit.cmd_render_icon(OUT_BLEND, ICON_256, ICON_512)
    mp.render_qa_sheet(OUT_BLEND, QA_PNG, cam_loc, target)


if __name__ == "__main__":
    build()
```

---

## 3. Phase 6 — Single-Machine Partial UE5 Import Manifest Template

Save as `build/manifest_<machine_slug>.json` to test-import ONE machine cleanly in ~30 seconds before merging its entries into `assets/packs/manifests/ue_import_manifest.json`:

```json
{
  "shared_macro_texture": "assets/textures/custom/shared/T_FF_MacroVariation_Linear.png",
  "materials": [
    {
      "name": "M_FF_ExampleMachine",
      "dest_folder": "/FantisFactory/TierXX/Materials",
      "texture_folder": "/FantisFactory/TierXX/Materials/Textures",
      "base_color": "assets/textures/custom/example_machine/T_FF_ExampleMachine_BaseColor.png",
      "normal_dx": "assets/textures/custom/example_machine/T_FF_ExampleMachine_NormalDX.png",
      "orm": "assets/textures/custom/example_machine/T_FF_ExampleMachine_ORM.png",
      "anti_tiling": {
        "MacroScaleA": 0.001,
        "MacroScaleB": 0.003,
        "MacroColorStrength": 0.0,
        "MacroRoughnessStrength": 0.0,
        "RoughnessMin": 0.08,
        "RoughnessMax": 0.95,
        "FarRoughness": 0.55,
        "DistanceBlendStart": 5000.0,
        "DistanceBlendRange": 8000.0,
        "DistanceRoughnessBlend": 0.0,
        "DistanceNormalFade": 0.0
      }
    }
  ],
  "derived_materials": [],
  "material_instances": [],
  "icons": [
    {
      "name": "T_Icon_ExampleMachine_256",
      "dest_folder": "/FantisFactoryIcons/TierXX/Icons",
      "file": "assets/exports/tierXX/icons/T_Icon_ExampleMachine_256.png"
    },
    {
      "name": "T_Icon_ExampleMachine_512",
      "dest_folder": "/FantisFactoryIcons/TierXX/Icons",
      "file": "assets/exports/tierXX/icons/T_Icon_ExampleMachine_512.png"
    }
  ],
  "meshes": [
    {
      "name": "SM_FF_ExampleMachine",
      "dest_folder": "/FantisFactory/TierXX/Meshes",
      "fbx": "assets/exports/tierXX/SM_FF_ExampleMachine.fbx",
      "scale": 1.0,
      "lod_group": "LargeProp",
      "lightmap_res": 128,
      "sockets": [
        { "name": "foot_01", "location": [175.0, 205.0, 100.0], "rotation": [0.0, 0.0, 0.0] }
      ],
      "materials": {
        "M_FF_ExampleMachine": "M_FF_ExampleMachine",
        "M_FF_WroughtIron": "M_FF_WroughtIron",
        "M_FF_PortVoid": "M_FF_PortVoid"
      }
    }
  ]
}
```

> Why zero `MacroColorStrength` / `MacroRoughnessStrength` / `Distance*`? Because the machine uses a unique `[0,1]` baked atlas rather than a world-space repeating wall/foundation tile, while keeping the **exact same 5-sampler graph** ensures **0 extra `ShaderMapHash`es**!

---

## 4. Phase 7 — C++ Wiring Reference

### Option A: Vanilla Machine Visual Overhaul (`FantisVisualPatcher.cpp`)
Add an `FFantisVisualOverride` entry to `FFantisVisualPatcher::GetOverrides()` in `FantisFactory/Source/FantisFactory/Private/FantisVisualPatcher.cpp`:

```cpp
[]() {
    FFantisVisualOverride O;
    O.Id = FName(TEXT("StageX_ExampleMachine"));
    O.TargetBuildableClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/.../Build_Example.Build_Example_C");
    O.TargetDescriptorClassPath = TEXT("/Game/FactoryGame/Buildable/Factory/.../Desc_Example.Desc_Example_C");
    O.PrimaryVanillaMeshName = TEXT("ExampleMk1_static");
    O.HideVanillaMeshNames = { TEXT("SM_VAT_Example_01") };
    O.ReplacementStaticMeshPath = TEXT("/FantisFactory/TierXX/Meshes/SM_FF_ExampleMachine.SM_FF_ExampleMachine");
    O.ReplacementSmallIconPath = TEXT("/FantisFactoryIcons/TierXX/Icons/T_Icon_ExampleMachine_256.T_Icon_ExampleMachine_256");
    O.ReplacementBigIconPath = TEXT("/FantisFactoryIcons/TierXX/Icons/T_Icon_ExampleMachine_512.T_Icon_ExampleMachine_512");
    O.bBlockVanillaColoring = true;
    O.HiddenVfxProxyMeshPath = TEXT("/FantisFactory/TierXX/Meshes/SM_FF_ExampleMachine_VfxSockets.SM_FF_ExampleMachine_VfxSockets");
    O.bSuppressDecoratorFogPlanes = true;
    O.bOverrideProductionIndicatorTransform = true;
    O.ProductionIndicatorRelativeLocation = FVector(0.0, 0.0, 0.0); // Set if relocated
    O.bDisableVatVfx = true; // Or set bRelocateChimneyVfx + ChimneyVfx* + SuppressVfxPropertyNames
    return O;
}()
```

### Option B: Brand-New Custom C++ Machine
1. Subclass the appropriate Satisfactory C++ base class (`AFGBuildableFactory`, `AFGBuildableManufacturer`, `AFGBuildableGenerator`, etc.) under `FantisFactory/Source/FantisFactory/Public/Buildables/` & `Private/Buildables/` — see [`FFBuildableSteamBoiler.h`](../../../../../FantisFactory/Source/FantisFactory/Public/Buildables/FFBuildableSteamBoiler.h) and [`FFBuildableWindmill.cpp`](../../../../../FantisFactory/Source/FantisFactory/Private/Buildables/FFBuildableWindmill.cpp).
2. Bind cached `UStaticMesh*` in `PostInitProperties()`, `OnConstruction()`, and *before* `Super::BeginPlay()`, keeping non-moving `UStaticMeshComponent`s and attached `UFGFactoryLegsComponent` at `EComponentMobility::Stationary`.
3. Root dynamically loaded CDO assets with `FFantisFactoryModule::KeepAssetAlive(...)`.
4. Register descriptor, recipe, and schematic unlock in [`FantisFactoryContent.cpp`](../../../../../FantisFactory/Source/FantisFactory/Private/FantisFactoryContent.cpp) and [`FantisProgressionContent.cpp`](../../../../../FantisFactory/Source/FantisFactory/Private/FantisProgressionContent.cpp).

---

## 5. Phase 9 — In-Game Playtest Verification Checklist

1. **Placement & Hologram:**
   - Place on flat Foundation (`8×8×4 m`) -> hologram green, snaps cleanly, `"Ground too uneven"` does NOT trigger.
   - Place on sloped natural terrain -> factory legs extend smoothly from `foot_01..0N` sockets (`Z=+100 cm`) with zero floating corner plinths.
2. **Ports & Logistics:**
   - Connect Conveyor Belts (`Mk.1+`) to every `Input*`/`Output*` -> belt enters the `1.88 m` hood cleanly (`10–14 cm` overlap), items disappear/emerge from recessed matte-black `M_FF_PortVoid` interior (zero bright backplate, zero floating black FogPlane square).
   - Connect Pipes (if fluid machine) -> pipe collar meets brass/iron flange with recessed matte-black `M_FF_PortVoid` disc inside, `>= 0.15 m` clearance from nearby stairs/plinths.
3. **Power & Production State:**
   - Connect Power Line -> cable attaches cleanly to your `PowerConnection` insulator tip (never floating in mid-air or clipping a roof), power sparks absent/clean.
   - Run production cycle -> `BP_ProductionIndicatorInstanced` sits firmly on its bracket and changes color (Red -> Yellow -> Green); no stray vanilla smoke/sparks outside chimney crowns.
4. **Save / Reload & Customizer:**
   - Save game while machine is running and reload -> zero crash (`mPipeConnections` / fluid sync safe), visuals & VFX suppression intact.
   - Aim Satisfactory Customizer color gun or toggle flashlight at close range -> white `Col` vertex color prevents unexpected black/inverted tinting, DirectX normals bump highlight correctly (`+Y` = down/lit from above), no Z-fighting flicker.
   - Walk/jump around & inside clearance volume -> `UCX_*` collision matches visual silhouette accurately.
