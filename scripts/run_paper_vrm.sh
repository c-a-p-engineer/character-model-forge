#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 2 || $# -gt 3 ]]; then
    echo "Usage: bash scripts/run_paper_vrm.sh VERIFIED_ADDON_ZIP NEW_OUTPUT_DIR [VOICE_DIRECTORY]" >&2
    exit 2
fi
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
archive=$(realpath -e -- "$1")
out=$(realpath -m -- "$2")
python=${FORGE_PYTHON:-/usr/bin/python3}
voice=()
if [[ $# == 3 ]]; then voice+=("$(realpath -e -- "$3")"); fi

printf '%s  %s\n' f305700eac4d48340c2845cdcad18964335760e4df4171a8f734daa4502a9479 "$archive" | sha256sum -c
cd -- "$repo"
mkdir -p -- "$(dirname -- "$out")"
mkdir -- "$out"
runtime=$(mktemp -d)
trap 'rm -rf -- "$runtime"' EXIT
"$python" -m zipfile -e "$archive" "$runtime"
export BLENDER_USER_RESOURCES="$runtime/blender-user"
unset DISPLAY WAYLAND_DISPLAY
"$python" scripts/forge.py build examples/fixtures/blonde-red-eyes/rig-4heads.json "$out/png-model"
if ! blender -b --factory-startup --offline-mode --python-exit-code 1 --python scripts/paper_vrm.py -- \
    "$out/png-model" "$runtime" "$out" > "$out/export.log" 2>&1; then
    tail -35 "$out/export.log" >&2
    exit 1
fi
node scripts/paper_viewer/verify.mjs "$out" "${voice[@]}"
"$python" scripts/paper_vrm_review.py "$out" "${voice[@]}"
