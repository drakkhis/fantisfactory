#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

ARCHIVE_SRC="${SML_ROOT}/Saved/ArchivedPlugins/FantisFactory"

FORCE_OVERWRITE="${FANTIS_ALLOW_SMOD_OVERWRITE:-0}"
SKIP_BUILD=0
UAT_EXTRA_ARGS=()
for arg in "$@"; do
  if [[ "${arg}" == "--force-overwrite" ]]; then
    FORCE_OVERWRITE=1
  elif [[ "${arg}" == "--skip-build" ]]; then
    SKIP_BUILD=1
  else
    UAT_EXTRA_ARGS+=("${arg}")
  fi
done

UAT_BUILD_ARGS=()
if [[ "${SKIP_BUILD}" == "0" ]]; then
  UAT_BUILD_ARGS+=("-build")
fi

SEMVER="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["SemVersion"])' "${REPO_ROOT}/FantisFactory/FantisFactory.uplugin")"
SMOD_PATH="${DIST_DIR}/FantisFactory-${SEMVER}.smod"
if [[ -f "${SMOD_PATH}" && "${FORCE_OVERWRITE}" != "1" ]]; then
  echo "ERROR: Release archive ${SMOD_PATH} already exists." >&2
  echo "       Refusing to package and overwrite dist/FantisFactory*.zip without --force-overwrite (prevents client .smod / server .zip desync)." >&2
  echo "       Bump SemVersion in FantisFactory/FantisFactory.uplugin or re-run with --force-overwrite." >&2
  exit 1
fi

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
  "${UAT_BUILD_ARGS[@]}" \
  -platform=Win64 \
  -server \
  -serverplatform=Win64+Linux \
  -nocompileeditor \
  -installed \
  -merge \
  "${UAT_EXTRA_ARGS[@]}"

echo "=== Verifying cooked Windows ShaderMapHash ceiling (expected == 5 across all 4 formats) ==="
python3 - \
  "${PLUGIN_DIR}/Saved/Cooked/Windows/FactoryGame/Mods/FantisFactory/Metadata/ShaderLibrarySource" \
  "${PLUGIN_DIR}/Saved/Cooked/Windows/FactoryGame/Mods/FantisFactory/Content" <<'PY'
import json, os, sys

primary_dir, fallback_dir = sys.argv[1], sys.argv[2]
expected_formats = [
    "PCD3D_SM5-PCD3D_SM5",
    "PCD3D_SM6-PCD3D_SM6",
    "SF_VULKAN_SM5-VULKAN_SM5",
    "SF_VULKAN_SM6-VULKAN_SM6",
]
expected_count = 5
errors = []

for fmt in expected_formats:
    fname = f"ShaderAssetInfo-FantisFactory-{fmt}.assetinfo.json"
    path = os.path.join(primary_dir, fname)
    if not os.path.isfile(path):
        path = os.path.join(fallback_dir, fname)
    if not os.path.isfile(path):
        errors.append(f"Missing cooked shader assetinfo: {fname}")
        continue
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    entries = data.get("ShaderCodeToAssets", [])
    hashes = {e["ShaderMapHash"] for e in entries if isinstance(e, dict) and e.get("ShaderMapHash")}
    print(f"  {fmt}: {len(hashes)} unique ShaderMapHash(es)")
    if len(hashes) != expected_count:
        errors.append(f"{fmt}: expected {expected_count} unique ShaderMapHashes, found {len(hashes)}")

if errors:
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)
    sys.exit(1)

print(f"Verified FantisFactory cooked Windows shaders: strictly {expected_count} ShaderMapHashes across all 4 formats.")
PY

echo "=== [3/3] Staging release archives to ${DIST_DIR} ==="
mkdir -p "${DIST_DIR}"
rm -f \
  "${DIST_DIR}/FantisFactory.zip" \
  "${DIST_DIR}/FantisFactory-Windows.zip" \
  "${DIST_DIR}/FantisFactory-WindowsServer.zip" \
  "${DIST_DIR}/FantisFactory-LinuxServer.zip"
cp -v "${ARCHIVE_SRC}"/FantisFactory*.zip "${DIST_DIR}/"

# Strip optional .pdb/.debug/.sym debug symbols from ALL staged release zips (merged + per-target)
# so .smod and platform zips stay compact and safely under ficsit.app's 1 GB / 100-chunk ceiling.
echo "=== Stripping optional debug symbols (.pdb/.debug/.sym) from staged release archives ==="
python3 - \
  "${DIST_DIR}/FantisFactory.zip" \
  "${DIST_DIR}/FantisFactory-Windows.zip" \
  "${DIST_DIR}/FantisFactory-WindowsServer.zip" \
  "${DIST_DIR}/FantisFactory-LinuxServer.zip" <<'PY'
import os, sys, zipfile

for src_path in sys.argv[1:]:
    if not os.path.isfile(src_path):
        continue
    tmp_path = src_path + ".stripped.tmp"
    removed = 0
    saved = 0
    with zipfile.ZipFile(src_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", allowZip64=True) as zout:
        for info in zin.infolist():
            if info.filename.endswith((".pdb", ".debug", ".sym")):
                removed += 1
                saved += info.compress_size
                continue
            data = zin.read(info.filename)
            zout.writestr(info, data)
    os.replace(tmp_path, src_path)
    print(f"{os.path.basename(src_path)}: stripped {removed} debug symbol file(s) ({saved / 1048576:.2f} MiB compressed).")
PY

if [[ -f "${DIST_DIR}/FantisFactory.zip" ]]; then
  cp -v "${DIST_DIR}/FantisFactory.zip" "${SMOD_PATH}"

  # Size gate protecting ficsit.app's 1 GB (1,000 MB / 100-chunk) upload ceiling
  WARN_MIB="${FANTIS_SMOD_WARN_MIB:-850}"
  MAX_MIB="${FANTIS_SMOD_MAX_MIB:-950}"
  SMOD_BYTES="$(stat -c%s "${SMOD_PATH}")"
  SMOD_MIB="$(python3 -c "print(f'{${SMOD_BYTES} / 1048576:.2f}')")"
  SMOD_MB="$(python3 -c "print(f'{${SMOD_BYTES} / 1000000:.2f}')")"
  WARN_BYTES="$(( WARN_MIB * 1048576 ))"
  MAX_BYTES="$(( MAX_MIB * 1048576 ))"
  echo "=== Release Size Gate: ${SMOD_PATH} = ${SMOD_MIB} MiB (${SMOD_MB} MB / ${SMOD_BYTES} bytes) ==="
  if (( SMOD_BYTES > MAX_BYTES )); then
    echo "ERROR: ${SMOD_PATH} (${SMOD_MIB} MiB) exceeds the ${MAX_MIB} MiB release ceiling (approaching ficsit.app's 1 GB cap)!" >&2
    exit 1
  elif (( SMOD_BYTES > WARN_BYTES )); then
    echo "WARNING: ${SMOD_PATH} (${SMOD_MIB} MiB) exceeds ${WARN_MIB} MiB soft warning threshold (max ${MAX_MIB} MiB)." >&2
  else
    echo "Size gate OK (${SMOD_MIB} MiB <= ${WARN_MIB} MiB warning / ${MAX_MIB} MiB hard cap)."
  fi
fi
echo "Done. Archives staged in ${DIST_DIR}."
