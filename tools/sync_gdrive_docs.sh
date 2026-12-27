#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
MANIFEST="${REPO_ROOT}/docs/gdrive_manifest.json"

if ! command -v gdrive >/dev/null 2>&1; then
  echo "ERROR: 'gdrive' CLI is not on PATH. Ensure the Google Drive plugin CLI is initialized." >&2
  exit 1
fi

if [[ ! -f "${MANIFEST}" ]]; then
  echo "ERROR: Manifest not found: ${MANIFEST}" >&2
  exit 1
fi

mapfile -t ENTRIES < <(python3 - "${MANIFEST}" <<'EOF'
import json, sys
with open(sys.argv[1], "r", encoding="utf-8") as f:
    data = json.load(f)
for item in data["files"]:
    print(f"{item['id']}\t{item['local_path']}\t{item['drive_name']}")
EOF
)

if [[ "${#ENTRIES[@]}" -eq 0 ]]; then
  echo "ERROR: No entries parsed from ${MANIFEST}" >&2
  exit 1
fi

echo "=== Syncing ${#ENTRIES[@]} FantisFactory docs from Google Drive ==="

for entry in "${ENTRIES[@]}"; do
  IFS=$'\t' read -r file_id rel_path drive_name <<< "${entry}"
  dest="${REPO_ROOT}/${rel_path}"
  mkdir -p "$(dirname "${dest}")"

  delay=2
  success=0
  for attempt in 1 2 3 4; do
    if gdrive readonly download "${file_id}" --out "${dest}" >/dev/null; then
      if [[ -s "${dest}" ]]; then
        size=$(wc -c < "${dest}")
        echo "  [OK] ${rel_path} (${size} bytes) <- ${drive_name} (${file_id})"
        success=1
        break
      fi
    fi
    echo "  [RETRY ${attempt}/4] ${drive_name} (${file_id}) failed or rate-limited; sleeping ${delay}s..." >&2
    sleep "${delay}"
    delay=$((delay * 2))
  done

  if [[ "${success}" -ne 1 ]]; then
    echo "ERROR: Failed to download ${drive_name} (${file_id}) after 4 attempts." >&2
    exit 1
  fi

  sleep 0.5
done

echo "=== All ${#ENTRIES[@]} Google Drive docs synced cleanly ==="
