#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

FAIL=0
pass() { echo "  [PASS] $*"; }
fail() { echo "  [FAIL] $*"; FAIL=1; }

echo "=== FantisFactory Development Environment Verification ==="

echo "[1/8] Unreal Engine 5.6.1-CSS & SML 3.12.1"
[[ -x "${UE_BUILD_SH}" ]] && pass "UE Build.sh: ${UE_BUILD_SH}" || fail "Missing ${UE_BUILD_SH}"
[[ -x "${UE_RUN_UAT}" ]] && pass "UE RunUAT.sh: ${UE_RUN_UAT}" || fail "Missing ${UE_RUN_UAT}"
[[ -x "${UE_EDITOR_CMD}" ]] && pass "UnrealEditor-Cmd: ${UE_EDITOR_CMD}" || fail "Missing ${UE_EDITOR_CMD}"
[[ -f "${UPROJECT}" ]] && pass "SML FactoryGame.uproject: ${UPROJECT}" || fail "Missing ${UPROJECT}"
[[ -L "${SML_ROOT}/Mods/FantisFactory" ]] && [[ "$(readlink -f "${SML_ROOT}/Mods/FantisFactory")" == "${PLUGIN_DIR}" ]] \
  && pass "SML Mods/FantisFactory symlink -> ${PLUGIN_DIR}" || fail "Broken or missing SML Mods/FantisFactory symlink"
[[ -L "${SML_ROOT}/Mods/FantisFactoryMedia" ]] && [[ "$(readlink -f "${SML_ROOT}/Mods/FantisFactoryMedia")" == "${MEDIA_PLUGIN_DIR}" ]] \
  && pass "SML Mods/FantisFactoryMedia symlink -> ${MEDIA_PLUGIN_DIR}" || fail "Broken or missing SML Mods/FantisFactoryMedia symlink"
[[ -L "${SML_ROOT}/Mods/FantisFactoryIcons" ]] && [[ "$(readlink -f "${SML_ROOT}/Mods/FantisFactoryIcons")" == "${ICONS_PLUGIN_DIR}" ]] \
  && pass "SML Mods/FantisFactoryIcons symlink -> ${ICONS_PLUGIN_DIR}" || fail "Broken or missing SML Mods/FantisFactoryIcons symlink"
[[ -L "${SML_ROOT}/Mods/FantisFactoryFauna" ]] && [[ "$(readlink -f "${SML_ROOT}/Mods/FantisFactoryFauna")" == "${FAUNA_PLUGIN_DIR}" ]] \
  && pass "SML Mods/FantisFactoryFauna symlink -> ${FAUNA_PLUGIN_DIR}" || fail "Broken or missing SML Mods/FantisFactoryFauna symlink"
[[ -d "${UE_WINE_MSVC}" ]] && pass "msvc-wine: ${UE_WINE_MSVC}" || fail "Missing msvc-wine at ${UE_WINE_MSVC}"

echo "[2/8] Satisfactory Game & Modding CLIs"
[[ -f "${GAME_ROOT}/CommunityResources/Docs/en-US.json" ]] && pass "Satisfactory Docs/en-US.json" || fail "Missing Docs/en-US.json"
[[ -f "${GAME_ROOT}/CommunityResources/FactoryGame.usmap" ]] && pass "Satisfactory FactoryGame.usmap" || fail "Missing FactoryGame.usmap"
command -v SatisfactoryModManager >/dev/null 2>&1 && pass "SatisfactoryModManager: $(command -v SatisfactoryModManager)" || fail "Missing SatisfactoryModManager"
[[ -x "${FICSIT_BIN}" ]] && pass "ficsit-cli: ${FICSIT_BIN}" || fail "Missing ${FICSIT_BIN}"
[[ -x "${RETOC_BIN}" ]] && pass "retoc: ${RETOC_BIN}" || fail "Missing ${RETOC_BIN}"
[[ -x "${WWISE_BIN}" ]] && pass "wwise-cli: ${WWISE_BIN}" || fail "Missing ${WWISE_BIN}"

echo "[3/8] Python .venv & Packages"
if [[ -x "${PYTHON_BIN}" ]] && "${PYTHON_BIN}" -c "import PIL, numpy, trimesh, pygltflib, requests, yaml, pydantic" 2>/dev/null; then
  pass "Python .venv with pillow, numpy, trimesh, pygltflib, requests, pyyaml, pydantic"
else
  fail "Python .venv missing or packages failed import"
fi

echo "[4/8] Google Drive Project Docs (11 files)"
DOCS_OK=1
for doc in PROJECT_MASTER_ROADMAP.md TIER_0{0,1,2,3,4,5,6,7,8,9}_WORKFLOW.md; do
  if [[ ! -s "${REPO_ROOT}/docs/${doc}" ]]; then
    fail "Missing or empty docs/${doc}"
    DOCS_OK=0
  fi
done
[[ "${DOCS_OK}" -eq 1 ]] && pass "All 11 roadmap & tier workflow markdown files present"

echo "[5/8] CC0 Asset Packs & UE-Ready PBR Textures"
PH_COUNT=$(find "${REPO_ROOT}/assets/textures/pbr_packs/polyhaven" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
ACG_COUNT=$(find "${REPO_ROOT}/assets/textures/pbr_packs/ambientcg" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
UE_COUNT=$(find "${REPO_ROOT}/assets/textures/ue_ready" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
MOD_COUNT=$(find "${REPO_ROOT}/assets/packs/polyhaven_models" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)
[[ "${PH_COUNT}" -ge 11 ]] && pass "Poly Haven PBR texture packs: ${PH_COUNT}" || fail "Expected >=11 Poly Haven PBR packs, got ${PH_COUNT}"
[[ "${ACG_COUNT}" -ge 7 ]] && pass "AmbientCG PBR texture packs: ${ACG_COUNT}" || fail "Expected >=7 AmbientCG PBR packs, got ${ACG_COUNT}"
[[ "${UE_COUNT}" -ge 18 ]] && pass "UE-ready packed ORM texture sets: ${UE_COUNT}" || fail "Expected >=18 UE-ready sets, got ${UE_COUNT}"
[[ "${MOD_COUNT}" -ge 10 ]] && pass "Poly Haven 3D prop packs: ${MOD_COUNT}" || fail "Expected >=10 3D model packs, got ${MOD_COUNT}"
[[ -s "${REPO_ROOT}/assets/textures/hdri/brown_photostudio_02_1k.hdr" ]] && pass "Studio HDRI present" || fail "Missing studio HDRI"

echo "[6/8] Blender 5.3.0, Extensions & UE5 Starter Template"
if command -v "${BLENDER_BIN}" >/dev/null 2>&1; then
  pass "Blender: $(${BLENDER_BIN} --version | head -n 1)"
else
  fail "Missing Blender at ${BLENDER_BIN}"
fi
[[ -s "${REPO_ROOT}/assets/blender/templates/FantisFactory_UE5_Starter.blend" ]] \
  && pass "Starter template: assets/blender/templates/FantisFactory_UE5_Starter.blend" \
  || fail "Missing FantisFactory_UE5_Starter.blend"
EXT_CHECK=$("${BLENDER_BIN}" --background --python-expr "
import addon_utils
enabled = {m for m in [a.module for a in __import__('bpy').context.preferences.addons]}
req = ['node_wrangler', 'extra_mesh_objects', 'boltfactory', 'looptools', 'bool_tool', 'archimesh', 'sapling_tree_gen', 'f2', 'mio3_uv']
missing = [r for r in req if not any(r in e for e in enabled)]
print('MISSING_EXTS=' + ','.join(missing))
" 2>/dev/null | grep "MISSING_EXTS=" || echo "MISSING_EXTS=check_failed")
if [[ "${EXT_CHECK}" == "MISSING_EXTS=" ]]; then
  pass "All 9 Blender modeling extensions enabled"
else
  fail "Blender extensions missing (${EXT_CHECK})"
fi

echo "[7/8] FantisFactory Plugin & Purity Checks"
for _pinfo in \
  "FantisFactory:${PLUGIN_DIR}" \
  "FantisFactoryMedia:${MEDIA_PLUGIN_DIR}" \
  "FantisFactoryIcons:${ICONS_PLUGIN_DIR}" \
  "FantisFactoryFauna:${FAUNA_PLUGIN_DIR}"; do
  _pname="${_pinfo%%:*}"
  _pdir="${_pinfo#*:}"
  [[ -f "${_pdir}/${_pname}.uplugin" ]] && pass "${_pname}.uplugin present" || fail "Missing ${_pname}.uplugin"
  [[ -s "${_pdir}/Resources/Icon128.png" ]] && pass "${_pname}/Resources/Icon128.png present" || fail "Missing ${_pname}/Resources/Icon128.png"
  STRAY_COUNT=$(find "${_pdir}/Content" -type f ! \( -name '*.uasset' -o -name '*.umap' \) 2>/dev/null | wc -l)
  UASSET_COUNT=$(find "${_pdir}/Content" -type f \( -name '*.uasset' -o -name '*.umap' \) 2>/dev/null | wc -l)
  [[ "${STRAY_COUNT}" -eq 0 ]] && pass "${_pname}/Content/ is pure (${UASSET_COUNT} .uasset/.umap file(s), 0 stray files)" || fail "${_pname}/Content/ contains ${STRAY_COUNT} non-UE stray file(s)"
done
if "${REPO_ROOT}/tools/run_tests.sh" >/dev/null 2>&1; then
  pass "C++20 standalone progression tests & Python tooling checks pass"
else
  fail "tools/run_tests.sh failed"
fi

echo "[8/8] Vanilla Satisfactory Reference Models & Specs"
[[ -x "${REPO_ROOT}/tools/extract_vanilla_models.sh" ]] \
  && pass "Extractor runner: tools/extract_vanilla_models.sh" \
  || fail "Missing or non-executable tools/extract_vanilla_models.sh"
[[ -s "${REPO_ROOT}/docs/vanilla_buildable_specs.json" ]] \
  && pass "Blueprint specs JSON: docs/vanilla_buildable_specs.json" \
  || fail "Missing or empty docs/vanilla_buildable_specs.json"
[[ -s "${REPO_ROOT}/docs/VANILLA_REFERENCE_MODELS.md" ]] \
  && pass "Reference catalog doc: docs/VANILLA_REFERENCE_MODELS.md" \
  || fail "Missing or empty docs/VANILLA_REFERENCE_MODELS.md"
RAW_GLB_COUNT=$(find "${REPO_ROOT}/assets/reference_models/raw_glbs" -name '*.glb' 2>/dev/null | wc -l)
[[ "${RAW_GLB_COUNT}" -ge 800 ]] \
  && pass "Extracted vanilla .glb meshes: ${RAW_GLB_COUNT}" \
  || fail "Expected >=800 extracted .glb meshes, got ${RAW_GLB_COUNT}"
T0_SYMLINK_COUNT=$(find "${REPO_ROOT}/assets/reference_models/by_tier/tier00" -type l -name '*.glb' 2>/dev/null | wc -l)
[[ "${T0_SYMLINK_COUNT}" -ge 10 ]] \
  && pass "Tier 0 reference .glb symlinks: ${T0_SYMLINK_COUNT}" \
  || fail "Expected >=10 Tier 0 .glb symlinks, got ${T0_SYMLINK_COUNT}"

echo "========================================================"
if [[ "${FAIL}" -eq 0 ]]; then
  echo "ALL CHECKS PASSED."
  exit 0
else
  echo "SOME CHECKS FAILED."
  exit 1
fi
