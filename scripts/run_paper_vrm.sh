#!/usr/bin/env bash
set -euo pipefail
if [[ $# -lt 2 ]]; then
    echo "Usage: bash scripts/run_paper_vrm.sh VERIFIED_ADDON_ZIP NEW_OUTPUT_DIR [VOICE_DIRECTORY] [--rig GUIDE] [--author NAME] [--joints] [--legacy]" >&2
    exit 2
fi
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
archive=$(realpath -e -- "$1")
out=$(realpath -m -- "$2")
python=${FORGE_PYTHON:-/usr/bin/python3}
shift 2
voice=()
verify=()
export_options=()
author_options=()
guide="$repo/examples/fixtures/blonde-red-eyes/rig-4heads.json"
while [[ $# -gt 0 ]]; do
    case "$1" in
        --rig)
            guide=$(realpath -e -- "${2:?Missing guide after --rig}")
            shift 2
            ;;
        --author)
            if [[ -z "${2:-}" || "$2" == -* || ! "$2" =~ [^[:space:]] ]]; then
                echo "--author requires a non-blank model author name" >&2
                exit 2
            fi
            author_options+=(--author "$2")
            shift 2
            ;;
        --joints)
            verify=(--joints)
            shift
            ;;
        --legacy)
            export_options=(--legacy)
            shift
            ;;
        *)
            if [[ "$1" == -* || ${#voice[@]} != 0 ]]; then
                echo "Unknown argument: $1" >&2
                exit 2
            fi
            voice=("$(realpath -e -- "$1")")
            shift
            ;;
    esac
done

if (( ${#author_options[@]} == 0 )); then
    case "$guide" in
        "$repo/examples/fixtures/blonde-red-eyes/rig-2heads.json"|\
        "$repo/examples/fixtures/blonde-red-eyes/rig-4heads.json"|\
        "$repo/examples/fixtures/blonde-red-eyes/rig-6heads.json")
            author_options=(--author "Character Model Forge")
            ;;
        *)
            echo "Pass --author NAME with the actual model author's credit for a custom rig." >&2
            exit 2
            ;;
    esac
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
"$python" scripts/forge.py build "$guide" "$out/png-model"
if ! blender -b --factory-startup --offline-mode --python-exit-code 1 --python scripts/paper_vrm.py -- \
    "$out/png-model" "$runtime" "$out" "${export_options[@]}" "${author_options[@]}" > "$out/export.log" 2>&1; then
    tail -35 "$out/export.log" >&2
    exit 1
fi
node scripts/paper_viewer/verify.mjs "$out" "${voice[@]}" "${verify[@]}"
if [[ ${#verify[@]} -gt 0 ]]; then
    "$python" scripts/paper_joint_review.py "$out"
else
    "$python" scripts/paper_vrm_review.py "$out" "${voice[@]}"
fi
