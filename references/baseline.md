# Narrated 2D baseline and next milestone

The saved baseline covers the existing 2-, 4-, and 6-head characters. Each uses its own annotated guide, the same eight-scene suite, and the same VOICEVOX narration and speech. The archive contains editable rig JSON and PNG tiles, three MP4s, pose sheets, per-run reports, the PCM speech and announcement inputs, and `checkpoint.json` with the Git revision, runtime versions, font hash and file hashes. The source illustrations and generation scripts live in Git. Asset and voice terms are documented in the [fixture notes](../examples/fixtures/blonde-red-eyes/README.md) and [motion guide](motion-suite.md).

## Rebuild from the pinned inputs

The tested Codex Cloud setup is x86-64 Linux with Python 3.13.5 and Pillow 11.1.0 at `/usr/bin/python3`, Python 3.12.14 with `venv` and pip for VOICEVOX, FFmpeg/ffprobe 7.1.5 with libx264, and Noto Sans CJK. The shell runner uses Git, curl when downloading, tar, dpkg-deb and GNU coreutils. Set `FORGE_PYTHON`, `FORGE_VOICE_PYTHON` or `FORGE_FONT` to the corresponding local paths if needed.

```bash
bash scripts/replay_baseline.sh output/baseline-cache output/replay --download
(cd output/replay && sha256sum -c baseline.zip.sha256)
```

The [download list](../scripts/baseline-downloads.txt) pins the four public inputs by exact filename, URL and SHA-256. After the download, omit `--download` to replay using a local cache. The runner installs the verified CPU wheel into a temporary virtual environment and renders locally. Use a new output directory each time. Pillow 11.1.0, FFmpeg and the font are provided by the environment, so the checkpoint records the environment against which the result was verified.

The gate requires all eight intended scenes, 769 frames at 24 fps per video, an identical neutral image, no clipped frame, and the same PCM timeline across all three versions. The renderer also decodes each complete video and checks that AAC audio is present. The ZIP and its checksum are saved under the run directory. Generated media and third-party binaries remain outside Git. Audio credit is `VOICEVOX:ずんだもん`.

## Replay from the saved PCM and timing

Extract the archive into a local directory and set `saved` to its path. This route uses the generated audio directly with the repository revision in `checkpoint.json`.

```bash
guide=examples/fixtures/blonde-red-eyes
for heads in 2 4 6; do
  /usr/bin/python3 scripts/motion_suite.py "$guide/rig-${heads}heads.json" \
    "$guide/motion-suite.json" "$saved/voice/zundamon.wav" \
    "$saved/voice/zundamon-timing.json" "output/restore-${heads}heads" \
    --narration "$saved/voice/narration"
done
```

## Selected next milestone

Improve **the wrist seam during the hand wave**, starting on the four-head fixture. The pose inspection already showed small contour notches on bent limbs. Each proportion now has a fixed playback and editable model, so the same wrist frames can be used for a direct visual comparison before the change is extended to the other proportions.

Compare a small local overlap or image-space warp at the wrist against the current rig. Keep the result only if peak wrist poses and in-between frames show a smoother contour in close-up, the neutral render remains pixel-identical, and the existing motion checks continue to pass for all three proportions. Use the same motion and voice inputs with the saved checkpoint. Stop after a bounded comparison and record the best result. This checkpoint selects the milestone. Implementation belongs to the next work session.
