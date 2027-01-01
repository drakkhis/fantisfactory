#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

mkdir -p "${BUILD_DIR}"

echo "=== [1/3] Compiling & running standalone C++20 core tests ==="
g++ -std=c++20 -Wall -Wextra -Werror \
  -I "${PLUGIN_DIR}/Source/FantisFactory/Public" \
  "${PLUGIN_DIR}/Tests/test_progression_core.cpp" \
  -o "${BUILD_DIR}/test_progression_core"
"${BUILD_DIR}/test_progression_core"

g++ -std=c++20 -Wall -Wextra -Werror \
  -I "${PLUGIN_DIR}/Source/FantisFactory/Public" \
  "${PLUGIN_DIR}/Tests/test_audio_core.cpp" \
  -o "${BUILD_DIR}/test_audio_core"
"${BUILD_DIR}/test_audio_core"

g++ -std=c++20 -Wall -Wextra -Werror \
  -I "${PLUGIN_DIR}/Source/FantisFactory/Public" \
  "${PLUGIN_DIR}/Tests/test_ui_theme_core.cpp" \
  -o "${BUILD_DIR}/test_ui_theme_core"
"${BUILD_DIR}/test_ui_theme_core"

g++ -std=c++20 -Wall -Wextra -Werror \
  -I "${PLUGIN_DIR}/Source/FantisFactory/Public" \
  "${PLUGIN_DIR}/Tests/test_icon_core.cpp" \
  -o "${BUILD_DIR}/test_icon_core"
"${BUILD_DIR}/test_icon_core"

g++ -std=c++20 -Wall -Wextra -Werror \
  -I "${PLUGIN_DIR}/Source/FantisFactory/Public" \
  "${PLUGIN_DIR}/Tests/test_main_menu_video_core.cpp" \
  -o "${BUILD_DIR}/test_main_menu_video_core"
"${BUILD_DIR}/test_main_menu_video_core"

g++ -std=c++20 -Wall -Wextra -Werror \
  -I "${PLUGIN_DIR}/Source/FantisFactory/Public" \
  "${PLUGIN_DIR}/Tests/test_drawbridge_core.cpp" \
  -o "${BUILD_DIR}/test_drawbridge_core"
"${BUILD_DIR}/test_drawbridge_core"

g++ -std=c++20 -Wall -Wextra -Werror \
  -I "${PLUGIN_DIR}/Source/FantisFactory/Public" \
  "${PLUGIN_DIR}/Tests/test_sign_autofill_core.cpp" \
  -o "${BUILD_DIR}/test_sign_autofill_core"
"${BUILD_DIR}/test_sign_autofill_core"

g++ -std=c++20 -Wall -Wextra -Werror \
  -I "${PLUGIN_DIR}/Source/FantisFactory/Public" \
  "${PLUGIN_DIR}/Tests/test_nudge_clearance_core.cpp" \
  -o "${BUILD_DIR}/test_nudge_clearance_core"
"${BUILD_DIR}/test_nudge_clearance_core"

g++ -std=c++20 -Wall -Wextra -Werror \
  -I "${PLUGIN_DIR}/Source/FantisFactory/Public" \
  "${PLUGIN_DIR}/Tests/test_material_finish_core.cpp" \
  -o "${BUILD_DIR}/test_material_finish_core"
"${BUILD_DIR}/test_material_finish_core"

echo "=== [2/3] Checking Python tooling syntax ==="
"${PYTHON_BIN}" -m py_compile \
  "${REPO_ROOT}/tools/inspect_vanilla.py" \
  "${REPO_ROOT}/tools/download_asset_packs.py" \
  "${REPO_ROOT}/tools/pack_pbr_for_ue.py" \
  "${REPO_ROOT}/tools/ue_import_pipeline.py" \
  "${REPO_ROOT}/tools/blender_ue_toolkit.py" \
  "${REPO_ROOT}/tools/normalize_icons.py" \
  "${REPO_ROOT}/tools/generate_high_contrast_icons.py" \
  "${REPO_ROOT}/tools/models/mesh_primitives.py" \
  "${REPO_ROOT}/tools/models/generate_wood_belt_textures.py" \
  "${REPO_ROOT}/tools/models/generate_iron_belt_textures.py" \
  "${REPO_ROOT}/tools/models/generate_t1_windmill_textures.py" \
  "${REPO_ROOT}/tools/models/generate_t2_textures.py" \
  "${REPO_ROOT}/tools/models/build_t0_stone_bloomery.py" \
  "${REPO_ROOT}/tools/models/build_t0_the_keep_hub.py" \
  "${REPO_ROOT}/tools/models/build_t0_wood_belt_and_poles.py" \
  "${REPO_ROOT}/tools/models/build_t0_woodcutters_axe.py" \
  "${REPO_ROOT}/tools/models/build_t0_items_pack.py" \
  "${REPO_ROOT}/tools/models/build_t0_items_pack_part2.py" \
  "${REPO_ROOT}/tools/models/build_t0_equipment_pack.py" \
  "${REPO_ROOT}/tools/models/build_t1_timber_windmill.py" \
  "${REPO_ROOT}/tools/models/build_t2_items_pack.py" \
  "${REPO_ROOT}/tools/models/build_t2_iron_belt_and_stackable_pole.py" \
  "${REPO_ROOT}/tools/models/build_t2_iron_conveyor_lift.py" \
  "${REPO_ROOT}/tools/models/build_t2_stone_power_post_mk2.py" \
  "${REPO_ROOT}/tools/models/build_t2_masonry_icons.py" \
  "${REPO_ROOT}/tools/models/build_t2_cobble_mason.py" \
  "${REPO_ROOT}/tools/models/build_t2_jump_and_landing_pads.py" \
  "${REPO_ROOT}/tools/models/build_t2_guild_kiln_and_stall.py" \
  "${REPO_ROOT}/tools/models/build_t2_spire_phase2.py" \
  "${REPO_ROOT}/tools/models/generate_t3_pipe_textures.py" \
  "${REPO_ROOT}/tools/models/build_t3_items_pack.py" \
  "${REPO_ROOT}/tools/models/build_t3_foundry_and_waterwheel.py" \
  "${REPO_ROOT}/tools/models/build_t3_steam_power_and_windmill.py" \
  "${REPO_ROOT}/tools/models/build_t3_pipes_and_cistern.py" \
  "${REPO_ROOT}/tools/models/build_t3_coach_and_depot.py" \
  "${REPO_ROOT}/tools/models/generate_t4_textures.py" \
  "${REPO_ROOT}/tools/models/generate_t4_belt_and_tube_textures.py" \
  "${REPO_ROOT}/tools/models/build_t4_items_pack.py" \
  "${REPO_ROOT}/tools/models/build_t4_spire_phase3.py" \
  "${REPO_ROOT}/tools/models/build_t4_machines_pack.py" \
  "${REPO_ROOT}/tools/models/build_t4_power_and_drafting.py" \
  "${REPO_ROOT}/tools/models/build_t4_drafting_pavilion.py" \
  "${REPO_ROOT}/tools/models/build_t4_belt_and_lift.py" \
  "${REPO_ROOT}/tools/models/build_t4_pneumatic_tubes.py" \
  "${REPO_ROOT}/tools/models/generate_t5_belt_textures.py" \
  "${REPO_ROOT}/tools/models/build_t5_items_pack.py" \
  "${REPO_ROOT}/tools/models/build_t5_machines_pack.py" \
  "${REPO_ROOT}/tools/models/build_t5_logistics_vehicles.py" \
  "${REPO_ROOT}/tools/models/build_t5_mam_pack.py" \
  "${REPO_ROOT}/tools/generate_t6_textures.py" \
  "${REPO_ROOT}/tools/models/build_t6_items_pack.py" \
  "${REPO_ROOT}/tools/models/build_t6_pipes_and_spire.py" \
  "${REPO_ROOT}/tools/models/build_t6_t7_steam_power.py" \
  "${REPO_ROOT}/tools/models/build_steam_expansion_pack.py" \
  "${REPO_ROOT}/tools/models/build_steam_expansion_heroes.py" \
  "${REPO_ROOT}/tools/models/build_t6_railways_pack.py" \
  "${REPO_ROOT}/tools/models/build_t6_train_pack.py" \
  "${REPO_ROOT}/tools/models/build_t6_stations_pack.py" \
  "${REPO_ROOT}/tools/models/build_t6_mam_pack.py" \
  "${REPO_ROOT}/tools/models/generate_t7_belt_textures.py" \
  "${REPO_ROOT}/tools/models/build_t7_items_equipment.py" \
  "${REPO_ROOT}/tools/models/build_t7_machines_logistics.py" \
  "${REPO_ROOT}/tools/models/build_t8_items_pack.py" \
  "${REPO_ROOT}/tools/models/build_t8_machines_pack.py" \
  "${REPO_ROOT}/tools/models/build_t8_spire_phase4.py" \
  "${REPO_ROOT}/tools/models/generate_t9_belt_textures.py" \
  "${REPO_ROOT}/tools/models/build_t9_items_pack.py" \
  "${REPO_ROOT}/tools/models/build_t9_machines_pack.py" \
  "${REPO_ROOT}/tools/models/build_t9_logistics_pack.py" \
  "${REPO_ROOT}/tools/models/build_t9_spire_phase5.py" \
  "${REPO_ROOT}/tools/models/build_sky_runic_circle.py" \
  "${REPO_ROOT}/tools/models/build_bifrost_beam_vfx.py" \
  "${REPO_ROOT}/tools/models/build_object_scanner_reskin.py" \
  "${REPO_ROOT}/tools/models/build_shared_indicator_lantern.py" \
  "${REPO_ROOT}/tools/models/build_phase4_customizer_icons.py" \
  "${REPO_ROOT}/tools/models/build_shop_conservatory_roofs.py" \
  "${REPO_ROOT}/tools/models/build_shop_clockwork_automaton.py" \
  "${REPO_ROOT}/tools/models/build_shop_guild_timber_wagon.py" \
  "${REPO_ROOT}/tools/models/build_shop_automaton_waystation.py" \
  "${REPO_ROOT}/tools/models/build_shop_drawbridges.py" \
  "${REPO_ROOT}/tools/models/build_t6_rail_drawbridge.py" \
  "${REPO_ROOT}/tools/models/build_t0_hub_lantern_post_d3d.py" \
  "${REPO_ROOT}/tools/models/regenerate_tatami_materials.py" \
  "${REPO_ROOT}/.agents/skills/fantisfactory-machine-from-concept/scripts/audit_single_machine.py" \
  "${REPO_ROOT}/tools/generate_buildables_registry.py" \
  "${REPO_ROOT}/tools/organize_reference_models.py" \
  "${REPO_ROOT}/tools/audio/generate_narrative_inventory.py" \
  "${REPO_ROOT}/tools/audio/validate_narrative_scripts.py" \
  "${REPO_ROOT}/tools/audio/build_ada_vo.py" \
  "${REPO_ROOT}/tools/audio/fetch_cc_audio.py" \
  "${REPO_ROOT}/tools/audio/build_sfx_pack.py" \
  "${REPO_ROOT}/tools/audio/build_boombox_tape.py" \
  "${REPO_ROOT}/tools/video/build_intro_video.py" \
  "${REPO_ROOT}/tools/video/build_main_menu_video.py" \
  "${REPO_ROOT}/tools/video/build_spire_slides.py" \
  "${REPO_ROOT}/tools/video/test_spire_slides_linux.py"

echo "=== [3/3] Checking Python CLI help & audio verification ==="
"${PYTHON_BIN}" "${REPO_ROOT}/tools/inspect_vanilla.py" --help >/dev/null
"${PYTHON_BIN}" "${REPO_ROOT}/tools/pack_pbr_for_ue.py" --help >/dev/null
if [ -d "${REPO_ROOT}/assets/exports/tier00/meshes" ] && [ -d "${REPO_ROOT}/assets/textures/ue_ready" ]; then
  "${PYTHON_BIN}" "${REPO_ROOT}/tools/ue_import_pipeline.py" --validate-only >/dev/null
fi
if [ -d "${REPO_ROOT}/assets/audio/sfx_mastered" ] && [ -d "${REPO_ROOT}/assets/audio/boombox_mastered" ] && [ -d "${REPO_ROOT}/assets/audio/ada_vo/wav_final" ]; then
  "${PYTHON_BIN}" "${REPO_ROOT}/tools/ue_import_pipeline.py" --manifest "${REPO_ROOT}/assets/packs/manifests/audio_pass_manifest.json" --validate-only >/dev/null
fi
if [ -d "${REPO_ROOT}/assets/video/spire_slides/ue_layers" ]; then
  "${PYTHON_BIN}" "${REPO_ROOT}/tools/ue_import_pipeline.py" --manifest "${REPO_ROOT}/assets/packs/manifests/ue_import_manifest_spire_slides.json" --validate-only >/dev/null
fi
"${PYTHON_BIN}" "${REPO_ROOT}/tools/ue_import_pipeline.py" --manifest "${REPO_ROOT}/assets/packs/manifests/ue_import_manifest_ui_theme.json" --validate-only >/dev/null
FEATURE_MANIFESTS=(
  "ue_import_manifest_customizer_finishes.json"
  "ue_import_manifest_pipe_finishes.json"
  "ue_import_manifest_pipe_meshes.json"
  "ue_import_manifest_drawbridges.json"
  "ue_import_manifest_rail_drawbridge.json"
  "ue_import_manifest_hub_crystal_ui.json"
  "ue_import_manifest_hub_stages.json"
  "ue_import_manifest_pioneer_colab.json"
  "ue_import_manifest_pioneer_1p_outfits.json"
  "ue_import_manifest_pioneer_helmets_mi.json"
  "ue_import_manifest_pioneer_outfits_mi.json"
  "ue_import_manifest_pioneer_meshes_only.json"
  "ue_import_manifest_pioneer_phase1.json"
  "ue_import_manifest_pioneer_phase2.json"
  "ue_import_manifest_pioneer_phase3.json"
  "ue_import_manifest_pioneer_phase4_5.json"
  "ue_import_manifest_dragon.json"
  "ue_import_manifest_cyclops.json"
  "ue_import_manifest_drakes.json"
  "ue_import_manifest_wyverns.json"
  "ue_import_manifest_wyvern_media_icons.json"
  "ue_import_manifest_eldritch_horror.json"
  "ue_import_manifest_eldritch_media.json"
  "ue_import_manifest_sfx_v2_and_drake_vo.json"
  "ue_import_manifest_steam_expansion.json"
)
for manifest_name in "${FEATURE_MANIFESTS[@]}"; do
  "${PYTHON_BIN}" "${REPO_ROOT}/tools/ue_import_pipeline.py" \
    --manifest "${REPO_ROOT}/assets/packs/manifests/${manifest_name}" \
    --validate-only >/dev/null
done
echo "Validated ${#FEATURE_MANIFESTS[@]} feature manifests."
if [ -f "${REPO_ROOT}/assets/packs/manifests/ue_import_manifest_high_contrast_icons.json" ] && [ -d "${REPO_ROOT}/assets/exports/ui_icons_hc" ] && [ -d "${REPO_ROOT}/assets/exports/ui_icons_mono" ]; then
  "${PYTHON_BIN}" "${REPO_ROOT}/tools/ue_import_pipeline.py" --manifest "${REPO_ROOT}/assets/packs/manifests/ue_import_manifest_high_contrast_icons.json" --validate-only >/dev/null
  "${PYTHON_BIN}" "${REPO_ROOT}/tools/generate_high_contrast_icons.py" --audit >/dev/null
fi
if [ -d "${REPO_ROOT}/assets/exports/tier00/icons" ]; then
  "${PYTHON_BIN}" "${REPO_ROOT}/tools/normalize_icons.py" --audit --no-qa >/dev/null
fi
"${PYTHON_BIN}" "${REPO_ROOT}/tools/audio/validate_narrative_scripts.py" >/dev/null
if [ -d "${REPO_ROOT}/assets/audio/sfx_mastered" ]; then
  "${PYTHON_BIN}" "${REPO_ROOT}/tools/audio/build_sfx_pack.py" --verify-only >/dev/null
fi
if [ -d "${REPO_ROOT}/assets/audio/boombox_mastered" ]; then
  "${PYTHON_BIN}" "${REPO_ROOT}/tools/audio/build_boombox_tape.py" --verify-only >/dev/null
fi

echo "All C++20 unit tests and Python tooling checks passed."
