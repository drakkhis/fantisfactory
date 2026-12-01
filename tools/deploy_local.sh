#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

ZIP_CANDIDATE=""

for candidate in "${DIST_DIR}/FantisFactory-Windows.zip" "${DIST_DIR}/FantisFactory.zip"; do
  if [[ -f "${candidate}" ]]; then
    ZIP_CANDIDATE="${candidate}"
    break
  fi
done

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

deploy_zip "${ZIP_CANDIDATE}" "${SATISSWAP_PROFILE_DIR}/FantisFactory"

if [[ -d "${GAME_ROOT}/FactoryGame/Mods" ]]; then
  deploy_zip "${ZIP_CANDIDATE}" "${GAME_ROOT}/FactoryGame/Mods/FantisFactory"
fi

HUD_TOOLTIPS_ZIP="${HUD_TOOLTIPS_ZIP:-}"
if [[ -z "${HUD_TOOLTIPS_ZIP}" ]]; then
  for candidate in \
    "${REPO_ROOT}/../HudItemTooltips/dist/HudItemTooltips-Windows.zip" \
    "${REPO_ROOT}/../HudItemTooltips/dist/HudItemTooltips.zip"; do
    if [[ -f "${candidate}" ]]; then
      HUD_TOOLTIPS_ZIP="${candidate}"
      break
    fi
  done
fi

if [[ -n "${HUD_TOOLTIPS_ZIP}" && -f "${HUD_TOOLTIPS_ZIP}" ]]; then
  deploy_zip "${HUD_TOOLTIPS_ZIP}" "${SATISSWAP_PROFILE_DIR}/HudItemTooltips"
  if [[ -d "${GAME_ROOT}/FactoryGame/Mods" ]]; then
    deploy_zip "${HUD_TOOLTIPS_ZIP}" "${GAME_ROOT}/FactoryGame/Mods/HudItemTooltips"
  fi
fi

echo "Deployed FantisFactory cleanly for local playtesting."
