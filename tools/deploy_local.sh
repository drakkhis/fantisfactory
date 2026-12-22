#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

find_plugin_zip() {
  local name="$1"
  shift
  for candidate in "$@"; do
    if [[ -f "${candidate}" ]]; then
      echo "${candidate}"
      return 0
    fi
  done
  return 1
}

ZIP_CANDIDATE="$(find_plugin_zip FantisFactory \
  "${DIST_DIR}/FantisFactory-Windows.zip" \
  "${DIST_DIR}/FantisFactory.zip" || true)"

if [[ -z "${ZIP_CANDIDATE}" ]]; then
  echo "ERROR: No packaged FantisFactory zip found in ${DIST_DIR}." >&2
  echo "Run ./tools/package_release.sh first." >&2
  exit 1
fi

deploy_zip() {
  local zip_path="$1"
  local dest_dir="$2"
  echo "=== Deploying ${zip_path} -> ${dest_dir} ==="
  rm -rf "${dest_dir}"
  mkdir -p "${dest_dir}"
  unzip -q -o "${zip_path}" -d "${dest_dir}"
  ls -la "${dest_dir}"
}

deploy_plugin() {
  local name="$1"
  local zip_path="$2"
  deploy_zip "${zip_path}" "${SATISSWAP_PROFILE_DIR}/${name}"
  if [[ -d "${GAME_ROOT}/FactoryGame/Mods" ]]; then
    deploy_zip "${zip_path}" "${GAME_ROOT}/FactoryGame/Mods/${name}"
  fi
}

deploy_plugin "FantisFactory" "${ZIP_CANDIDATE}"

for pack in FantisFactoryMedia FantisFactoryIcons FantisFactoryFauna; do
  PACK_ZIP="$(find_plugin_zip "${pack}" \
    "${DIST_DIR}/${pack}-Windows.zip" || true)"
  if [[ -n "${PACK_ZIP}" && -f "${PACK_ZIP}" ]]; then
    deploy_plugin "${pack}" "${PACK_ZIP}"
  else
    echo "ERROR: No packaged ${pack}-Windows.zip found in ${DIST_DIR}." >&2
    echo "Run ./tools/package_asset_packs.sh first." >&2
    exit 1
  fi
done

HUD_TOOLTIPS_ZIP="${HUD_TOOLTIPS_ZIP:-}"
if [[ -z "${HUD_TOOLTIPS_ZIP}" ]]; then
  HUD_TOOLTIPS_ZIP="$(find_plugin_zip HudItemTooltips \
    "${REPO_ROOT}/../HudItemTooltips/dist/HudItemTooltips-Windows.zip" \
    "${REPO_ROOT}/../HudItemTooltips/dist/HudItemTooltips.zip" || true)"
fi

if [[ -n "${HUD_TOOLTIPS_ZIP}" && -f "${HUD_TOOLTIPS_ZIP}" ]]; then
  deploy_plugin "HudItemTooltips" "${HUD_TOOLTIPS_ZIP}"
fi

echo "Deployed FantisFactory + companion asset packs cleanly for local playtesting."
