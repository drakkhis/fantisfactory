#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

PACK_MEDIA=0
PACK_ICONS=0
PACK_FAUNA=0
FORCE_OVERWRITE="${FANTIS_ALLOW_SMOD_OVERWRITE:-0}"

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
    --force-overwrite) FORCE_OVERWRITE=1 ;;
    -h|--help)
      echo "Usage: $0 [--media] [--icons] [--fauna] [--all] [--force-overwrite]"
      exit 0
      ;;
    *)
      echo "Unknown option: ${arg}" >&2
      exit 1
      ;;
  esac
done

if [[ "${PACK_MEDIA}" -eq 0 && "${PACK_ICONS}" -eq 0 && "${PACK_FAUNA}" -eq 0 ]]; then
  PACK_MEDIA=1
  PACK_ICONS=1
  PACK_FAUNA=1
fi

package_content_pack() {
  local dlc_name="$1"
  local plugin_dir="$2"
  local archive_src="${SML_ROOT}/Saved/ArchivedPlugins/${dlc_name}"
  local uplugin="${plugin_dir}/${dlc_name}.uplugin"
  local semver
  semver="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["SemVersion"])' "${uplugin}")"
  local smod_path="${DIST_DIR}/${dlc_name}-${semver}.smod"
  if [[ -f "${smod_path}" && "${FORCE_OVERWRITE}" != "1" ]]; then
    echo "ERROR: Release archive ${smod_path} already exists." >&2
    echo "       Refusing to package ${dlc_name} and overwrite dist/${dlc_name}*.zip without --force-overwrite (prevents client .smod / server .zip desync)." >&2
    echo "       Bump SemVersion in ${uplugin} or re-run with --force-overwrite." >&2
    exit 1
  fi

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
  rm -f "${DIST_DIR}/${dlc_name}"*.zip
  cp -v "${archive_src}/${dlc_name}"*.zip "${DIST_DIR}/"

  # Stage NonUFS Movies/* (IntroFrames, MainMenuFrames, etc.) into the content-only
  # FantisFactoryMedia archives so FantisFactoryMedia stays 100% C++-free (zero DLLs/SOs).
  if [[ -d "${plugin_dir}/Movies" ]]; then
    if [[ "${dlc_name}" == "FantisFactoryMedia" ]]; then
      local intro_jpgs mainmenu_jpgs
      intro_jpgs="$(find "${plugin_dir}/Movies/IntroFrames" -maxdepth 1 -type f -name '*.jpg' 2>/dev/null | wc -l)"
      mainmenu_jpgs="$(find "${plugin_dir}/Movies/MainMenuFrames" -maxdepth 1 -type f -name '*.jpg' 2>/dev/null | wc -l)"
      if [[ "${intro_jpgs}" -lt 1500 ]]; then
        echo "ERROR: ${plugin_dir}/Movies/IntroFrames has only ${intro_jpgs} .jpg frame(s) (expected >=1500)." >&2
        echo "       IntroFrames/*.jpg are gitignored; regenerate via tools/video/build_intro_video.py or restore from off-repo media backup." >&2
        exit 1
      fi
      if [[ "${mainmenu_jpgs}" -lt 1 ]]; then
        echo "ERROR: ${plugin_dir}/Movies/MainMenuFrames has 0 .jpg frames (expected >=1)." >&2
        echo "       MainMenuFrames/*.jpg are gitignored; regenerate via tools/video/build_main_menu_video.py from assets/video/main_menu_raw.mkv or restore from off-repo media backup." >&2
        exit 1
      fi
    fi
    echo "=== Staging Movies/* into ${dlc_name} Windows archives ==="
    python3 - "${plugin_dir}" "${DIST_DIR}/${dlc_name}-Windows.zip" "${DIST_DIR}/${dlc_name}.zip" <<'PY'
import pathlib, sys, zipfile

plugin_dir = pathlib.Path(sys.argv[1])
win_zip = pathlib.Path(sys.argv[2])
merged_zip = pathlib.Path(sys.argv[3])
movies_dir = plugin_dir / "Movies"
files = sorted(p for p in movies_dir.rglob("*") if p.is_file())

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
print(f"Staged {len(files)} Movies/* file(s) via Python zipfile.")
PY
  fi

  if [[ -f "${DIST_DIR}/${dlc_name}.zip" ]]; then
    cp -v "${DIST_DIR}/${dlc_name}.zip" "${smod_path}"
  fi

  # Verify 0 shader archives were cooked into the content-only pack
  local shader_count
  shader_count="$(find "${plugin_dir}/Saved/Cooked/Windows" -name '*.ushaderbytecode' 2>/dev/null | wc -l)"
  if [[ "${shader_count}" -ne 0 ]]; then
    echo "ERROR: Expected 0 shader archives in ${dlc_name}, found ${shader_count}!" >&2
    exit 1
  fi
  echo "Verified ${dlc_name}: 0 shader archives, staged ${smod_path}"
  ls -lh "${DIST_DIR}/${dlc_name}"*.zip "${smod_path}"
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
