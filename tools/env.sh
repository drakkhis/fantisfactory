#!/usr/bin/env bash
# Shared environment variables for FantisFactory scripts.

if [[ -n "${BASH_SOURCE[0]:-}" ]]; then
  _TOOLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
else
  _TOOLS_DIR="$(cd "$(dirname "$0")" && pwd)"
fi

export REPO_ROOT="$(cd "${_TOOLS_DIR}/.." && pwd)"
export UE_ROOT="${UE_ROOT:-/mnt/Workspace/UnrealEngineCSS}"
export SML_ROOT="${SML_ROOT:-/mnt/Workspace/Antigravity/SatisfactorySpaceElevatorMOD/tools/SatisfactoryModLoader}"
export UPROJECT="${UPROJECT:-${SML_ROOT}/FactoryGame.uproject}"
export GAME_ROOT="${GAME_ROOT:-/mnt/Games/SteamLibrary/steamapps/common/Satisfactory}"
export SERVER_ROOT="${SERVER_ROOT:-/mnt/Games/SatisfactoryDedicatedServer}"
export REMOTE_SERVER_SSH="${REMOTE_SERVER_SSH:-drakkhis@192.168.50.103}"
export REMOTE_SERVER_MODS_DIR="${REMOTE_SERVER_MODS_DIR:-/home/drakkhis/SatisfactoryDedicatedServer/FactoryGame/Mods}"
export REMOTE_SERVER_SERVICE="${REMOTE_SERVER_SERVICE:-satisfactory.service}"
export SATISSWAP_PROFILE_DIR="${SATISSWAP_PROFILE_DIR:-/home/drakkhis/.local/share/SatisSwap/profiles/FanyisFactory Testing}"
export UE_WINE_MSVC="${UE_WINE_MSVC:-/home/drakkhis/.local/share/msvc-wine}"
export BLENDER_BIN="${BLENDER_BIN:-/usr/bin/blender}"
export COMFYUI_ROOT="${COMFYUI_ROOT:-/mnt/Workspace/Comfy-Desktop}"
export PYTHON_BIN="${PYTHON_BIN:-${REPO_ROOT}/.venv/bin/python}"
export FICSIT_BIN="${FICSIT_BIN:-${REPO_ROOT}/tools/bin/ficsit}"
export RETOC_BIN="${RETOC_BIN:-${REPO_ROOT}/tools/bin/retoc}"
export WWISE_BIN="${WWISE_BIN:-${REPO_ROOT}/tools/bin/wwise-cli}"
export UE_EDITOR_CMD="${UE_EDITOR_CMD:-${UE_ROOT}/Engine/Binaries/Linux/UnrealEditor-Cmd}"
export UE_BUILD_SH="${UE_BUILD_SH:-${UE_ROOT}/Engine/Build/BatchFiles/Linux/Build.sh}"
export UE_RUN_UAT="${UE_RUN_UAT:-${UE_ROOT}/Engine/Build/BatchFiles/RunUAT.sh}"
export PLUGIN_DIR="${REPO_ROOT}/FantisFactory"
export MEDIA_PLUGIN_DIR="${REPO_ROOT}/FantisFactoryMedia"
export ICONS_PLUGIN_DIR="${REPO_ROOT}/FantisFactoryIcons"
export FAUNA_PLUGIN_DIR="${REPO_ROOT}/FantisFactoryFauna"
export DIST_DIR="${REPO_ROOT}/dist"
export BUILD_DIR="${REPO_ROOT}/build"
