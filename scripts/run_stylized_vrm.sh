#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 2 ]]; then
    echo "Usage: bash scripts/run_stylized_vrm.sh VERIFIED_ADDON_ZIP NEW_OUTPUT_DIR [PAPER_FRONT_PNG] [--voice DIRECTORY] [--previous-front PNG] [--budget TRIANGLES] [--style pbr|unlit|mtoon] [--lens-locks] [--uv-atlas] [--views JSON] [--fit-front-face] [--facial-flow-detail] [--hair-guides JSON] [--hair-variant shell|ribbon] [--refine-hair] [--rear-hair-pigment] [--reference-finish] [--anime-head] [--mesh-architecture G|H] [--surface-guides JSON] [--stills | --export-only]" >&2
    exit 2
fi
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
archive=$(realpath -e -- "$1")
out=$(realpath -m -- "$2")
python=${FORGE_PYTHON:-/usr/bin/python3}
shift 2
comparison=()
voice=()
export_options=()
viewer_options=()
export_only=false
if [[ $# -gt 0 && "$1" != --* ]]; then
    comparison=(--paper-front "$(realpath -e -- "$1")")
    shift
fi
while [[ $# -gt 0 ]]; do
    case "$1" in
        --voice)
            voice=("$(realpath -e -- "${2:?Missing voice directory}")")
            shift 2
            ;;
        --previous-front)
            comparison+=(--previous-front "$(realpath -e -- "${2:?Missing previous render}")")
            shift 2
            ;;
        --budget|--style|--hair-variant|--mesh-architecture)
            export_options+=("$1" "${2:?Missing option value}")
            shift 2
            ;;
        --views|--hair-guides|--surface-guides)
            export_options+=("$1" "$(realpath -e -- "${2:?Missing views manifest}")")
            shift 2
            ;;
        --lens-locks|--uv-atlas|--fit-front-face|--facial-flow-detail|--refine-hair|--rear-hair-pigment|--reference-finish|--anime-head)
            export_options+=("$1")
            shift
            ;;
        --export-only)
            export_only=true
            shift
            ;;
        --stills)
            viewer_options+=(--stills)
            shift
            ;;
        *)
            echo "Unknown argument: $1" >&2
            exit 2
            ;;
    esac
done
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
    "$out/png-model" "$runtime" "$out" "${export_options[@]}" > "$out/export.log" 2>&1; then
    tail -40 "$out/export.log" >&2
    exit 1
fi
if "$export_only"; then
    exit 0
fi
node scripts/paper_viewer/verify.mjs "$out" --stylized "${voice[@]}" "${viewer_options[@]}"
if [[ ${#viewer_options[@]} -gt 0 ]]; then
    exit 0
fi
if [[ ${#voice[@]} -gt 0 ]]; then
    comparison+=(--voice "${voice[0]}")
fi
"$python" scripts/stylized_review.py "$out" "$fixture/blonde-red-eyes-4heads.png" "${comparison[@]}"
