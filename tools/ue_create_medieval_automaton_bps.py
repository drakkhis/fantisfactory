#!/usr/bin/env python3
"""
Headless UE 5.6.1-CSS script to create/update the 3 child Blueprints for the
Ironclad Knight Automaton under /FantisFactory/Shop/Vehicles/:

  1. BP_FF_MedievalAutomaton_Proxy        (parent: BP_Golfcart_Proxy_C)
  2. BP_FF_MedievalAutomaton              (parent: BP_Golfcart_C)
  3. Equip_FF_MedievalAutomatonDispenser  (parent: Equip_GolfCartDispenser_C)

Run via UnrealEditor-Cmd:
  /mnt/Workspace/UnrealEngineCSS/Engine/Binaries/Linux/UnrealEditor-Cmd \
    /mnt/Workspace/Antigravity/fantisfactory/tools/reference/sml/FactoryGame.uproject \
    -DisablePlugins=LaserPointer -run=pythonscript \
    -script=/mnt/Workspace/Antigravity/fantisfactory/tools/ue_create_medieval_automaton_bps.py \
    -unattended -nop4 -nosplash -NullRHI
"""

import unreal

DEST_FOLDER = "/FantisFactory/Shop/Vehicles"


def _load_or_create_child_bp(asset_name: str, parent_class_path: str) -> unreal.Blueprint:
    asset_path = f"{DEST_FOLDER}/{asset_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        bp = unreal.EditorAssetLibrary.load_asset(asset_path)
        assert bp is not None, f"Failed to load existing BP: {asset_path}"
        unreal.log(f"[BP] Loaded existing {asset_path}")
        return bp

    parent_cls = unreal.load_object(None, parent_class_path)
    assert parent_cls is not None, f"Failed to load parent class: {parent_class_path}"

    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent_cls)
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    bp = asset_tools.create_asset(asset_name, DEST_FOLDER, unreal.Blueprint, factory)
    assert bp is not None, f"Failed to create BP: {asset_path}"
    unreal.log(f"[BP] Created child Blueprint {asset_path} (parent={parent_class_path})")
    return bp


def _set_prop_safe(obj, names, value, label: str) -> bool:
    for n in names:
        try:
            obj.set_editor_property(n, value)
            unreal.log(f"  [SET] {label}.{n} = {value}")
            return True
        except Exception:
            pass
    unreal.log_warning(f"  [WARN] Could not set {label} property from {names}")
    return False


def main() -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(DEST_FOLDER):
        unreal.EditorAssetLibrary.make_directory(DEST_FOLDER)

    # 1. Proxy Blueprint
    proxy_bp = _load_or_create_child_bp(
        "BP_FF_MedievalAutomaton_Proxy",
        "/Game/FactoryGame/Buildable/Vehicle/Golfcart/BP_Golfcart_Proxy.BP_Golfcart_Proxy_C",
    )
    unreal.BlueprintEditorLibrary.compile_blueprint(proxy_bp)
    proxy_mesh = unreal.load_asset("/FantisFactory/Shop/Meshes/SM_FF_MedievalAutomaton_Proxy")
    assert proxy_mesh is not None, "SM_FF_MedievalAutomaton_Proxy must be imported first!"
    proxy_cdo = unreal.get_default_object(proxy_bp.generated_class())
    try:
        smc = proxy_cdo.get_editor_property("static_mesh_component")
        if smc is not None:
            smc.set_editor_property("static_mesh", proxy_mesh)
            unreal.log("  [SET] BP_FF_MedievalAutomaton_Proxy.static_mesh_component.static_mesh = SM_FF_MedievalAutomaton_Proxy")
    except Exception as exc:
        unreal.log_warning(f"  [WARN] Proxy static_mesh_component update skipped: {exc}")
    unreal.BlueprintEditorLibrary.compile_blueprint(proxy_bp)
    unreal.EditorAssetLibrary.save_loaded_asset(proxy_bp, only_if_is_dirty=False)

    # 2. Vehicle Blueprint
    veh_bp = _load_or_create_child_bp(
        "BP_FF_MedievalAutomaton",
        "/Game/FactoryGame/Buildable/Vehicle/Golfcart/BP_Golfcart.BP_Golfcart_C",
    )
    unreal.BlueprintEditorLibrary.compile_blueprint(veh_bp)
    veh_cdo = unreal.get_default_object(veh_bp.generated_class())
    _set_prop_safe(veh_cdo, ("mDisplayName", "m_display_name"), unreal.Text("Ironclad Knight Automaton"), "BP_FF_MedievalAutomaton")
    _set_prop_safe(veh_cdo, ("mProxyActorClass", "m_proxy_actor_class"), proxy_bp.generated_class(), "BP_FF_MedievalAutomaton")
    desc_cls = unreal.load_object(None, "/Script/FantisFactory.Desc_FF_MedievalAutomaton")
    if desc_cls is not None:
        _set_prop_safe(veh_cdo, ("mGolfCardItemClass", "m_golf_card_item_class"), desc_cls, "BP_FF_MedievalAutomaton")
    recipe_cls = unreal.load_object(None, "/Script/FantisFactory.Recipe_FF_MedievalAutomaton")
    if recipe_cls is not None:
        _set_prop_safe(veh_cdo, ("mBuiltWithRecipe", "m_built_with_recipe"), recipe_cls, "BP_FF_MedievalAutomaton")
    unreal.BlueprintEditorLibrary.compile_blueprint(veh_bp)
    unreal.EditorAssetLibrary.save_loaded_asset(veh_bp, only_if_is_dirty=False)

    # 3. Equipment Dispenser Blueprint
    disp_bp = _load_or_create_child_bp(
        "Equip_FF_MedievalAutomatonDispenser",
        "/Game/FactoryGame/Equipment/GolfCart/Equip_GolfCartDispenser.Equip_GolfCartDispenser_C",
    )
    unreal.BlueprintEditorLibrary.compile_blueprint(disp_bp)
    disp_cdo = unreal.get_default_object(disp_bp.generated_class())
    _set_prop_safe(disp_cdo, ("mGolfCartClass", "m_golf_cart_class"), veh_bp.generated_class(), "Equip_FF_MedievalAutomatonDispenser")
    unreal.BlueprintEditorLibrary.compile_blueprint(disp_bp)
    unreal.EditorAssetLibrary.save_loaded_asset(disp_bp, only_if_is_dirty=False)

    unreal.log("[OK] Created and saved all 3 Ironclad Knight Automaton Blueprints!")


if __name__ == "__main__":
    main()
