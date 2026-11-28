#!/usr/bin/env bash
# Rebuild the fixed three-proportion checkpoint on x86-64 Linux.
set -euo pipefail

if [[ $# -lt 2 || $# -gt 3 || (${3:-} != "" && ${3:-} != "--download") ]]; then
  echo "Usage: bash scripts/replay_baseline.sh CACHE OUTPUT [--download]" >&2
  exit 2
fi
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cache=$(realpath -m -- "$1")
out=$(realpath -m -- "$2")
render_python=${FORGE_PYTHON:-/usr/bin/python3}
voice_python=${FORGE_VOICE_PYTHON:-python3}
font=${FORGE_FONT:-/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc}

[[ "$(uname -sm)" == "Linux x86_64" && ! -e "$out" && -r "$font" ]] || {
  echo "Expected x86-64 Linux, a new output path, and a readable Japanese font." >&2
  exit 1
}
for tool in git ffmpeg ffprobe sha256sum tar dpkg-deb; do
  command -v "$tool" >/dev/null || { echo "Missing tool: $tool" >&2; exit 1; }
done
"$render_python" -c 'import PIL; assert PIL.__version__ == "11.1.0", PIL.__version__'
"$voice_python" -c 'import sys; assert sys.version_info >= (3, 10), sys.version'
mkdir -p -- "$cache"
partial=
trap 'if [[ -n "$partial" ]]; then rm -f -- "$partial"; fi' EXIT
while read -r checksum name url; do
  if [[ ! -f "$cache/$name" ]]; then
    [[ ${3:-} == --download ]] || { echo "Missing cached input: $cache/$name" >&2; exit 1; }
    partial=$(mktemp "$cache/download.XXXXXX")
    curl --fail --silent --show-error --location --retry 2 --max-time 120 "$url" -o "$partial"
    printf '%s  %s\n' "$checksum" "$partial" | sha256sum --check --status
    mv -- "$partial" "$cache/$name"
    partial=
  fi
  (cd -- "$cache" && printf '%s  %s\n' "$checksum" "$name" | sha256sum --check)
done < "$repo/scripts/baseline-downloads.txt"

runtime=$(mktemp -d)
trap 'rm -rf -- "$runtime"' EXIT
"$voice_python" -m venv "$runtime/voice"
"$runtime/voice/bin/python" -m pip install --quiet --no-index --no-deps \
  "$cache/voicevox_core-0.17.1-cp310-abi3-manylinux_2_34_x86_64.whl"
tar -xzf "$cache/onnxruntime.tgz" -C "$runtime"
dpkg-deb -x "$cache/open-jtalk-mecab-naist-jdic_1.11-5_all.deb" "$runtime/dictionary"
mkdir -p -- "$(dirname -- "$out")"
mkdir -- "$out"
cd -- "$repo"
guide=examples/fixtures/blonde-red-eyes
"$runtime/voice/bin/python" scripts/voicevox_sample.py \
  "$runtime/voicevox_onnxruntime-linux-x64-1.17.3/lib/libvoicevox_onnxruntime.so" \
  "$runtime/dictionary/var/lib/mecab/dic/open-jtalk/naist-jdic" "$cache/0.vvm" \
  "$out/voice" --suite "$guide/motion-suite.json"

for proportion in 2 4 6; do
  echo "Rendering ${proportion}-head fixture"
  "$render_python" scripts/motion_suite.py "$guide/rig-${proportion}heads.json" "$guide/motion-suite.json" \
    "$out/voice/zundamon.wav" "$out/voice/zundamon-timing.json" "$out/${proportion}heads" \
    --font "$font" --narration "$out/voice/narration"
done
"$render_python" scripts/save_baseline.py "$out" "$font"
(cd -- "$out" && sha256sum baseline.zip > baseline.zip.sha256)
