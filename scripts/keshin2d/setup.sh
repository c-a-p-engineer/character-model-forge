#!/usr/bin/env bash
# Install the pinned engine and isolated Python dependencies beside an existing Forge checkout.
set -euo pipefail
target=${1:?Usage: setup.sh SETUP_DIR}
pin=028bd9a61c1f65f2b73f2a41460ba01eb9221dee
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mkdir -p -- "$target"
if [[ ! -d "$target/upstream/.git" ]]; then
  git init -q "$target/upstream"
fi
if ! git -C "$target/upstream" cat-file -e "$pin^{commit}" 2>/dev/null; then
  git -C "$target/upstream" fetch --depth 1 https://github.com/rotejin/Keshin2D.git "$pin"
fi
git -C "$target/upstream" checkout --detach "$pin"
"${PYTHON:-python3}" -m venv "$target/venv"
"$target/venv/bin/python" -m pip install -r "$here/requirements.txt"
for tool in node "${CHROMIUM:-chromium}" ffmpeg ffprobe; do command -v "$tool"; done
