#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 2 || $# -gt 3 ]]; then
    echo "Usage: bash scripts/run_stylized_vrm.sh VERIFIED_ADDON_ZIP NEW_OUTPUT_DIR [PAPER_FRONT_PNG]" >&2
    exit 2
fi
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
archive=$(realpath -e -- "$1")
out=$(realpath -m -- "$2")
python=${FORGE_PYTHON:-/usr/bin/python3}
comparison=()
if [[ $# -eq 3 ]]; then
    comparison=(--paper-front "$(realpath -e -- "$3")")
fi
printf '%s  %s\n' f305700eac4d48340c2845cdcad18964335760e4df4171a8f734daa4502a9479 "$archive" | sha256sum -c
cd -- "$repo"
mkdir -p -- "$(dirname -- "$out")"
mkdir -- "$out"
runtime=$(mktemp -d)
trap 'rm -rf -- "$runtime"' EXIT
"$python" -m zipfile -e "$archive" "$runtime"
export BLENDER_USER_RESOURCES="$runtime/blender-user"
unset DISPLAY WAYLAND_DISPLAY
fixture=examples/fixtures/blonde-red-eyes
"$python" scripts/forge.py build "$fixture/rig-4heads.json" "$out/png-model"
if ! blender -b --factory-startup --offline-mode --python-exit-code 1 --python scripts/stylized_vrm.py -- \
    "$out/png-model" "$runtime" "$out" > "$out/export.log" 2>&1; then
    tail -40 "$out/export.log" >&2
    exit 1
fi
node scripts/paper_viewer/verify.mjs "$out" --stylized
"$python" scripts/stylized_review.py "$out" "$fixture/blonde-red-eyes-4heads.png" "${comparison[@]}"
