#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

ZIP_CANDIDATE=""
for candidate in "${DIST_DIR}/FantisFactory-LinuxServer.zip"; do
  if [[ -f "${candidate}" ]]; then
    ZIP_CANDIDATE="${candidate}"
    break
  fi
done

if [[ -z "${ZIP_CANDIDATE}" ]]; then
  echo "ERROR: No packaged FantisFactory-LinuxServer.zip found in ${DIST_DIR}." >&2
  echo "Run ./tools/package_release.sh first." >&2
  exit 1
fi

if [[ ! -d "${SERVER_ROOT}/FactoryGame" ]]; then
  echo "ERROR: Dedicated server root not found at ${SERVER_ROOT}/FactoryGame." >&2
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

mkdir -p "${SERVER_ROOT}/FactoryGame/Mods"
deploy_zip "${ZIP_CANDIDATE}" "${SERVER_ROOT}/FactoryGame/Mods/FantisFactory"

for pack in FantisFactoryMedia FantisFactoryIcons; do
  PACK_ZIP=""
  for candidate in \
    "${DIST_DIR}/${pack}-LinuxServer.zip" \
    "${SML_ROOT}/Saved/ArchivedPlugins/${pack}/${pack}-LinuxServer.zip"; do
    if [[ -f "${candidate}" ]]; then
      PACK_ZIP="${candidate}"
      break
    fi
  done
  if [[ -n "${PACK_ZIP}" && -f "${PACK_ZIP}" ]]; then
    deploy_zip "${PACK_ZIP}" "${SERVER_ROOT}/FactoryGame/Mods/${pack}"
  else
    echo "ERROR: ${pack}-LinuxServer.zip not found; run ./tools/package_asset_packs.sh first." >&2
    exit 1
  fi
done

HUD_TOOLTIPS_ZIP="${HUD_TOOLTIPS_ZIP:-}"
if [[ -z "${HUD_TOOLTIPS_ZIP}" ]]; then
  for candidate in \
    "${REPO_ROOT}/../HudItemTooltips/dist/HudItemTooltips-LinuxServer.zip" \
    "${SML_ROOT}/Saved/ArchivedPlugins/HudItemTooltips/HudItemTooltips-LinuxServer.zip"; do
    if [[ -f "${candidate}" ]]; then
      HUD_TOOLTIPS_ZIP="${candidate}"
      break
    fi
  done
fi

if [[ -n "${HUD_TOOLTIPS_ZIP}" && -f "${HUD_TOOLTIPS_ZIP}" ]]; then
  deploy_zip "${HUD_TOOLTIPS_ZIP}" "${SERVER_ROOT}/FactoryGame/Mods/HudItemTooltips"
else
  echo "WARN: HudItemTooltips-LinuxServer.zip not found; ensure HudItemTooltips is installed in ${SERVER_ROOT}/FactoryGame/Mods/." >&2
fi

echo "Deployed FantisFactory + companion packs LinuxServer cleanly to ${SERVER_ROOT}."
