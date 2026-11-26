#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tools/env.sh
source "${SCRIPT_DIR}/env.sh"

export DOTNET_ROOT="${REPO_ROOT}/tools/dotnet"
export PATH="${DOTNET_ROOT}:${PATH}"
export LD_LIBRARY_PATH="${REPO_ROOT}/tools/bin:${LD_LIBRARY_PATH:-}"

BIN_DLL="${REPO_ROOT}/tools/vanilla_extractor/FantisExtractor/bin/Release/net10.0/FantisExtractor.dll"
PROG_CS="${REPO_ROOT}/tools/vanilla_extractor/FantisExtractor/Program.cs"
USMAP_CS="${REPO_ROOT}/tools/vanilla_extractor/FantisExtractor/SatisfactoryUsmapMappingsProvider.cs"
if [[ ! -f "${BIN_DLL}" || "${PROG_CS}" -nt "${BIN_DLL}" || "${USMAP_CS}" -nt "${BIN_DLL}" ]]; then
  echo "Building FantisExtractor (Release)..."
  "${DOTNET_ROOT}/dotnet" build "${REPO_ROOT}/tools/vanilla_extractor/FantisExtractor/FantisExtractor.csproj" -c Release --no-restore
fi

exec "${DOTNET_ROOT}/dotnet" "${BIN_DLL}" "$@"
