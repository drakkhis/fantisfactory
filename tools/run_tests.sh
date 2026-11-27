#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

mkdir -p "${BUILD_DIR}"

echo "=== [1/2] Compiling & running standalone C++20 progression core tests ==="
g++ -std=c++20 -Wall -Wextra -Werror \
  -I "${PLUGIN_DIR}/Source/FantisFactory/Public" \
  "${PLUGIN_DIR}/Tests/test_progression_core.cpp" \
  -o "${BUILD_DIR}/test_progression_core"
"${BUILD_DIR}/test_progression_core"

echo "=== [2/2] Checking Python tooling syntax & CLI help ==="
"${PYTHON_BIN}" -m py_compile \
  "${REPO_ROOT}/tools/inspect_vanilla.py" \
  "${REPO_ROOT}/tools/download_asset_packs.py" \
  "${REPO_ROOT}/tools/pack_pbr_for_ue.py" \
  "${REPO_ROOT}/tools/ue_import_pipeline.py" \
  "${REPO_ROOT}/tools/blender_ue_toolkit.py" \
  "${REPO_ROOT}/tools/models/generate_wood_belt_textures.py" \
  "${REPO_ROOT}/tools/models/build_t0_stone_bloomery.py" \
  "${REPO_ROOT}/tools/models/build_t0_wood_belt_and_poles.py" \
  "${REPO_ROOT}/tools/models/build_t0_woodcutters_axe.py" \
  "${REPO_ROOT}/tools/models/build_t0_items_pack.py" \
  "${REPO_ROOT}/tools/models/build_t0_items_pack_part2.py" \
  "${REPO_ROOT}/tools/models/build_t0_equipment_pack.py" \
  "${REPO_ROOT}/tools/generate_buildables_registry.py" \
  "${REPO_ROOT}/tools/organize_reference_models.py"

"${PYTHON_BIN}" "${REPO_ROOT}/tools/inspect_vanilla.py" --help >/dev/null
"${PYTHON_BIN}" "${REPO_ROOT}/tools/pack_pbr_for_ue.py" --help >/dev/null
"${PYTHON_BIN}" "${REPO_ROOT}/tools/ue_import_pipeline.py" --validate-only >/dev/null

echo "All C++20 unit tests and Python tooling checks passed."
