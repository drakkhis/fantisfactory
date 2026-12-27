#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
DIST_DIR="${REPO_ROOT}/dist"
UPDATER_MANIFEST="${REPO_ROOT}/updater/Cargo.toml"

if [[ -f "${SCRIPT_DIR}/env.sh" ]]; then
  # shellcheck source=tools/env.sh
  source "${SCRIPT_DIR}/env.sh"
fi

BUILD_LINUX=0
BUILD_WINDOWS=0

if [[ $# -eq 0 ]]; then
  BUILD_LINUX=1
  BUILD_WINDOWS=1
else
  for arg in "$@"; do
    case "${arg}" in
      --linux) BUILD_LINUX=1 ;;
      --windows) BUILD_WINDOWS=1 ;;
      --all)
        BUILD_LINUX=1
        BUILD_WINDOWS=1
        ;;
      -h|--help)
        echo "Usage: $0 [--linux] [--windows] [--all]"
        exit 0
        ;;
      *)
        echo "Unknown option: ${arg}" >&2
        exit 1
        ;;
    esac
  done
fi

mkdir -p "${DIST_DIR}"

if [[ "${BUILD_LINUX}" -eq 1 ]]; then
  echo "=== Building FantisFactory Updater (Linux x86_64) ==="
  cargo build --manifest-path "${UPDATER_MANIFEST}" --release
  cp -v "${REPO_ROOT}/updater/target/release/fantisfactory-updater" \
    "${DIST_DIR}/FantisFactoryUpdater-linux-x86_64"
  chmod +x "${DIST_DIR}/FantisFactoryUpdater-linux-x86_64"
  file "${DIST_DIR}/FantisFactoryUpdater-linux-x86_64"
  ls -lh "${DIST_DIR}/FantisFactoryUpdater-linux-x86_64"
fi

if [[ "${BUILD_WINDOWS}" -eq 1 ]]; then
  echo "=== Building FantisFactory Updater (Windows x86_64 single-file .exe) ==="
  if ! rustup target list --installed | grep -qx 'x86_64-pc-windows-msvc'; then
    echo "Installing Rust target x86_64-pc-windows-msvc..."
    rustup target add x86_64-pc-windows-msvc
  fi

  MSVC_ROOT="${UE_WINE_MSVC:-${HOME}/.local/share/msvc-wine}"
  if [[ ! -d "${MSVC_ROOT}" ]]; then
    echo "ERROR: msvc-wine SDK directory not found at ${MSVC_ROOT}" >&2
    exit 1
  fi

  MSVC_VER="$(ls -1 "${MSVC_ROOT}/VC/Tools/MSVC" | sort -V | tail -n 1)"
  KITS_ROOT="${MSVC_ROOT}/kits"
  if [[ ! -e "${KITS_ROOT}" ]]; then
    KITS_ROOT="${MSVC_ROOT}/Windows Kits"
  fi
  SDK_VER="$(ls -1 "${KITS_ROOT}/10/Lib" | sort -V | tail -n 1)"

  MSVC_LIB="${MSVC_ROOT}/VC/Tools/MSVC/${MSVC_VER}/lib/x64"
  UM_LIB="${KITS_ROOT}/10/Lib/${SDK_VER}/um/x64"
  UCRT_LIB="${KITS_ROOT}/10/Lib/${SDK_VER}/ucrt/x64"

  for d in "${MSVC_LIB}" "${UM_LIB}" "${UCRT_LIB}"; do
    if [[ ! -d "${d}" ]]; then
      echo "ERROR: Expected Windows SDK lib directory not found: ${d}" >&2
      exit 1
    fi
  done

  echo "Using MSVC ${MSVC_VER} + Windows SDK ${SDK_VER} via lld-link (+crt-static)"

  SEP=$'\x1f'
  ENCODED_FLAGS="-C${SEP}target-feature=+crt-static${SEP}-L${SEP}native=${MSVC_LIB}${SEP}-L${SEP}native=${UM_LIB}${SEP}-L${SEP}native=${UCRT_LIB}"

  CARGO_TARGET_X86_64_PC_WINDOWS_MSVC_LINKER="lld-link" \
  CC_x86_64_pc_windows_msvc="clang-cl" \
  AR_x86_64_pc_windows_msvc="llvm-lib" \
  CARGO_ENCODED_RUSTFLAGS="${ENCODED_FLAGS}" \
  cargo build \
    --manifest-path "${UPDATER_MANIFEST}" \
    --release \
    --target x86_64-pc-windows-msvc

  cp -v "${REPO_ROOT}/updater/target/x86_64-pc-windows-msvc/release/fantisfactory-updater.exe" \
    "${DIST_DIR}/FantisFactoryUpdater.exe"

  file "${DIST_DIR}/FantisFactoryUpdater.exe"
  ls -lh "${DIST_DIR}/FantisFactoryUpdater.exe"

  if command -v llvm-objdump >/dev/null 2>&1; then
    echo "=== Verifying Windows PE DLL imports (must be built-in OS DLLs only) ==="
    DLL_IMPORTS="$(llvm-objdump -p "${DIST_DIR}/FantisFactoryUpdater.exe" | grep -E '^\s*DLL Name:' || true)"
    echo "${DLL_IMPORTS}"
    if echo "${DLL_IMPORTS}" | grep -iEq 'vcruntime|msvcp|libgcc|libwinpthread|libstdc\+\+'; then
      echo "ERROR: Unexpected non-OS runtime DLL dependency detected!" >&2
      exit 1
    fi
  fi
fi

echo "Done. Updater artifacts ready in ${DIST_DIR}."
