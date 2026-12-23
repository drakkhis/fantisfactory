#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

DEPLOY_REMOTE_SERVER="${DEPLOY_REMOTE_SERVER:-1}"
REQUIRE_REMOTE_SERVER=0
for arg in "$@"; do
  case "${arg}" in
    --no-server) DEPLOY_REMOTE_SERVER=0 ;;
    --require-server) DEPLOY_REMOTE_SERVER=1; REQUIRE_REMOTE_SERVER=1 ;;
  esac
done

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

if [[ "${DEPLOY_REMOTE_SERVER}" == "1" && -n "${REMOTE_SERVER_SSH:-}" ]]; then
  echo "=== Syncing LinuxServer builds -> ${REMOTE_SERVER_SSH}:${REMOTE_SERVER_MODS_DIR} ==="
  SERVER_ZIPS=()
  for mod in FantisFactory FantisFactoryMedia FantisFactoryIcons FantisFactoryFauna; do
    SZIP="$(find_plugin_zip "${mod}" "${DIST_DIR}/${mod}-LinuxServer.zip" || true)"
    if [[ -z "${SZIP}" || ! -f "${SZIP}" ]]; then
      echo "ERROR: Missing ${DIST_DIR}/${mod}-LinuxServer.zip for remote dedicated server sync." >&2
      exit 1
    fi
    SERVER_ZIPS+=("${mod}:${SZIP}")
  done

  if ssh -o BatchMode=yes -o ConnectTimeout=5 "${REMOTE_SERVER_SSH}" "test -d '${REMOTE_SERVER_MODS_DIR}'" 2>/dev/null; then
    REMOTE_TMP="/tmp/fantisfactory_deploy_$$"
    ssh -o BatchMode=yes "${REMOTE_SERVER_SSH}" "mkdir -p '${REMOTE_TMP}'"
    for pair in "${SERVER_ZIPS[@]}"; do
      mod="${pair%%:*}"
      szip="${pair#*:}"
      echo "  Uploading $(basename "${szip}") -> ${REMOTE_SERVER_SSH}:${REMOTE_TMP}/${mod}.zip"
      scp -q -o BatchMode=yes "${szip}" "${REMOTE_SERVER_SSH}:${REMOTE_TMP}/${mod}.zip"
    done

    echo "=== Stopping ${REMOTE_SERVER_SERVICE}, unpacking mods, and restarting server ==="
    ssh -o BatchMode=yes "${REMOTE_SERVER_SSH}" bash -s -- "${REMOTE_SERVER_MODS_DIR}" "${REMOTE_TMP}" "${REMOTE_SERVER_SERVICE}" <<'REMOTE_EOF'
set -euo pipefail
MODS_DIR="$1"
TMP_DIR="$2"
SERVICE="$3"

cleanup() { rm -rf "${TMP_DIR}"; }
trap cleanup EXIT

if systemctl --user list-unit-files "${SERVICE}" >/dev/null 2>&1; then
  echo "Stopping user service ${SERVICE}..."
  systemctl --user stop "${SERVICE}" || true
fi

for mod in FantisFactory FantisFactoryMedia FantisFactoryIcons FantisFactoryFauna; do
  if [[ -f "${TMP_DIR}/${mod}.zip" ]]; then
    echo "  Unpacking ${mod} -> ${MODS_DIR}/${mod}"
    rm -rf "${MODS_DIR:?}/${mod}"
    mkdir -p "${MODS_DIR}/${mod}"
    unzip -q -o "${TMP_DIR}/${mod}.zip" -d "${MODS_DIR}/${mod}"
  fi
done

if systemctl --user list-unit-files "${SERVICE}" >/dev/null 2>&1; then
  echo "Starting user service ${SERVICE}..."
  systemctl --user start "${SERVICE}"
  sleep 2
  STATE="$(systemctl --user is-active "${SERVICE}" || true)"
  echo "Service ${SERVICE} state: ${STATE}"
  if [[ "${STATE}" != "active" ]]; then
    systemctl --user status "${SERVICE}" --no-pager || true
    exit 1
  fi
fi

ls -la "${MODS_DIR}"
REMOTE_EOF
    echo "Synced & restarted remote dedicated server (${REMOTE_SERVER_SSH}) cleanly."
  else
    if [[ "${REQUIRE_REMOTE_SERVER}" == "1" ]]; then
      echo "ERROR: Remote dedicated server ${REMOTE_SERVER_SSH} is unreachable or ${REMOTE_SERVER_MODS_DIR} is missing." >&2
      exit 1
    else
      echo "WARNING: Remote dedicated server ${REMOTE_SERVER_SSH} unreachable; skipped remote sync (local deploy succeeded)." >&2
    fi
  fi
fi
