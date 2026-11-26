#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

if [[ ! -x "${UE_BUILD_SH}" ]]; then
  echo "ERROR: Unreal Build.sh not found at ${UE_BUILD_SH}" >&2
  exit 1
fi

if [[ ! -f "${UPROJECT}" ]]; then
  echo "ERROR: FactoryGame.uproject not found at ${UPROJECT}" >&2
  exit 1
fi

echo "=== Building FactoryEditor Linux Development (with FantisFactory plugin) ==="
exec "${UE_BUILD_SH}" FactoryEditor Linux Development -Project="${UPROJECT}" -NoHotReload "$@"
