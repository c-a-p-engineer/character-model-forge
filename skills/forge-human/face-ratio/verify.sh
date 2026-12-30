#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cxx="${CXX:-g++}"
"$cxx" -std=c++17 -O2 -Wall -Wextra -Wpedantic -Werror test.cpp -o "$tmp/test"
"$tmp/test"
"$cxx" -std=c++17 -O2 -Wall -Wextra -Wpedantic -Werror main.cpp -o "$tmp/face-ratio"
"$tmp/face-ratio" > "$tmp/default.json"
"$tmp/face-ratio" > "$tmp/repeat.json"
cmp "$tmp/default.json" "$tmp/repeat.json"
"$tmp/face-ratio" --aperture .19 --mouth-width .4 > "$tmp/variant.json"
python3 - "$tmp/default.json" "$tmp/variant.json" <<'PY'
import json,sys,math
a,b=(json.load(open(p)) for p in sys.argv[1:])
assert a["geometry_proxy_valid"] and a["mesh_collision_valid"] is None
assert math.isclose(sum(a["vertical_F"]),1)
assert math.isclose(a["eye_aperture_F"],.16)
assert math.isclose(b["eye_aperture_F"],.19)
assert math.isclose(b["mouth_width_W"],.4)
assert a!=b
PY
for bad in nan inf 0 -1 1e300 '0.2abc'; do
    if "$tmp/face-ratio" --aperture "$bad" > "$tmp/bad.json" 2>"$tmp/error"; then
        echo "Unexpected success: $bad" >&2; exit 1
    fi
    test ! -s "$tmp/bad.json"
done
if "$tmp/face-ratio" --unknown 1 || "$tmp/face-ratio" --width .8 --width .9 || "$tmp/face-ratio" --aperture; then
    exit 1
fi
echo 'CLI checks passed (including deterministic JSON and invalid-input rejection)'
