#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

PACK_MEDIA=0
PACK_ICONS=0
PACK_FAUNA=0

if [[ $# -eq 0 ]]; then
  PACK_MEDIA=1
  PACK_ICONS=1
  PACK_FAUNA=1
else
  for arg in "$@"; do
    case "${arg}" in
      --media) PACK_MEDIA=1 ;;
      --icons) PACK_ICONS=1 ;;
      --fauna) PACK_FAUNA=1 ;;
      --all)
        PACK_MEDIA=1
        PACK_ICONS=1
        PACK_FAUNA=1
        ;;
      -h|--help)
        echo "Usage: $0 [--media] [--icons] [--fauna] [--all]"
        exit 0
        ;;
      *)
        echo "Unknown option: ${arg}" >&2
        exit 1
        ;;
    esac
  done
fi

package_content_pack() {
  local dlc_name="$1"
  local plugin_dir="$2"
  local archive_src="${SML_ROOT}/Saved/ArchivedPlugins/${dlc_name}"
  local uplugin="${plugin_dir}/${dlc_name}.uplugin"
  local semver
  semver="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["SemVersion"])' "${uplugin}")"

  echo "========================================================"
  echo "=== Packaging ${dlc_name} v${semver} (Windows, WindowsServer, LinuxServer) ==="
  echo "========================================================"
  "${UE_RUN_UAT}" \
    -ScriptsForProject="${UPROJECT}" \
    PackagePlugin \
    -project="${UPROJECT}" \
    -clientconfig=Shipping \
    -serverconfig=Shipping \
    -utf8output \
    -DLCName="${dlc_name}" \
    -platform=Win64 \
    -server \
    -serverplatform=Win64+Linux \
    -nocompileeditor \
    -installed \
    -merge

  mkdir -p "${DIST_DIR}"
  rm -f "${DIST_DIR}/${dlc_name}"*.zip "${DIST_DIR}/${dlc_name}-${semver}.smod"
  cp -v "${archive_src}/${dlc_name}"*.zip "${DIST_DIR}/"

  # Stage NonUFS Movies/IntroFrames into the content-only FantisFactoryMedia archives
  # so FantisFactoryMedia stays 100% C++-free (zero DLLs/SOs).
  if [[ -d "${plugin_dir}/Movies/IntroFrames" ]]; then
    echo "=== Staging Movies/IntroFrames into ${dlc_name} Windows archives ==="
    python3 - "${plugin_dir}" "${DIST_DIR}/${dlc_name}-Windows.zip" "${DIST_DIR}/${dlc_name}.zip" <<'PY'
import pathlib, sys, zipfile

plugin_dir = pathlib.Path(sys.argv[1])
win_zip = pathlib.Path(sys.argv[2])
merged_zip = pathlib.Path(sys.argv[3])
frames_dir = plugin_dir / "Movies" / "IntroFrames"
files = sorted(p for p in frames_dir.rglob("*") if p.is_file())

def add_files(zip_path: pathlib.Path, prefix: str) -> None:
    if not zip_path.is_file():
        return
    with zipfile.ZipFile(zip_path, "a", compression=zipfile.ZIP_STORED) as zf:
        existing = set(zf.namelist())
        for f in files:
            arcname = f"{prefix}{f.relative_to(plugin_dir).as_posix()}"
            if arcname not in existing:
                zf.write(f, arcname)

add_files(win_zip, "")
add_files(merged_zip, "Windows/")
print(f"Staged {len(files)} IntroFrames file(s) via Python zipfile.")
PY
  fi

  if [[ -f "${DIST_DIR}/${dlc_name}.zip" ]]; then
    cp -v "${DIST_DIR}/${dlc_name}.zip" "${DIST_DIR}/${dlc_name}-${semver}.smod"
  fi

  # Verify 0 shader archives were cooked into the content-only pack
  local shader_count
  shader_count="$(find "${plugin_dir}/Saved/Cooked/Windows" -name '*.ushaderbytecode' 2>/dev/null | wc -l)"
  if [[ "${shader_count}" -ne 0 ]]; then
    echo "ERROR: Expected 0 shader archives in ${dlc_name}, found ${shader_count}!" >&2
    exit 1
  fi
  echo "Verified ${dlc_name}: 0 shader archives, staged ${DIST_DIR}/${dlc_name}-${semver}.smod"
  ls -lh "${DIST_DIR}/${dlc_name}"*.zip "${DIST_DIR}/${dlc_name}-${semver}.smod"
}

if [[ "${PACK_MEDIA}" -eq 1 ]]; then
  package_content_pack "FantisFactoryMedia" "${MEDIA_PLUGIN_DIR}"
fi

if [[ "${PACK_ICONS}" -eq 1 ]]; then
  package_content_pack "FantisFactoryIcons" "${ICONS_PLUGIN_DIR}"
fi

if [[ "${PACK_FAUNA}" -eq 1 ]]; then
  package_content_pack "FantisFactoryFauna" "${FAUNA_PLUGIN_DIR}"
fi

echo "Done packaging requested FantisFactory companion asset pack(s)."
