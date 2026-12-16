#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

ARCHIVE_SRC="${SML_ROOT}/Saved/ArchivedPlugins/FantisFactory"

echo "=== [1/3] Running C++20 unit tests & Python checks ==="
"${REPO_ROOT}/tools/run_tests.sh"

echo "=== [2/3] Packaging FantisFactory for Windows, WindowsServer, LinuxServer ==="
UE_WINE_MSVC="${UE_WINE_MSVC}" \
WINE_MSVC_SHORT_PREFIX="${SML_ROOT}" \
WINE_MSVC_SHORT_DRIVE="s" \
"${UE_RUN_UAT}" \
  -ScriptsForProject="${UPROJECT}" \
  PackagePlugin \
  -project="${UPROJECT}" \
  -clientconfig=Shipping \
  -serverconfig=Shipping \
  -utf8output \
  -DLCName=FantisFactory \
  -build \
  -platform=Win64 \
  -server \
  -serverplatform=Win64+Linux \
  -nocompileeditor \
  -installed \
  -merge

echo "=== [3/3] Staging release archives to ${DIST_DIR} ==="
mkdir -p "${DIST_DIR}"
rm -f \
  "${DIST_DIR}/FantisFactory.zip" \
  "${DIST_DIR}/FantisFactory-Windows.zip" \
  "${DIST_DIR}/FantisFactory-WindowsServer.zip" \
  "${DIST_DIR}/FantisFactory-LinuxServer.zip"
cp -v "${ARCHIVE_SRC}"/FantisFactory*.zip "${DIST_DIR}/"

# Strip optional .pdb/.debug/.sym debug symbols from the merged release archive so multi-target
# .smod uploads stay safely under ficsit.app's 1 GB / 100-chunk ceiling with zero runtime impact.
if [[ -f "${DIST_DIR}/FantisFactory.zip" ]]; then
  echo "=== Stripping optional debug symbols (.pdb/.debug/.sym) from merged release archive ==="
  zip -d "${DIST_DIR}/FantisFactory.zip" "*.pdb" "*.debug" "*.sym" || true
  SEMVER="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["SemVersion"])' "${REPO_ROOT}/FantisFactory/FantisFactory.uplugin")"
  cp -v "${DIST_DIR}/FantisFactory.zip" "${DIST_DIR}/FantisFactory-${SEMVER}.smod"
fi
echo "Done. Archives staged in ${DIST_DIR}."
