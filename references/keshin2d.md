# Keshin2D on Codex Cloud

## Status and scope

The guided Keshin2D backend produces a native `model.json` and registered `parts/*.png`. The November 29, 2026 Cloud run used the upstream WebGL2 engine with no camera or microphone. It used a waist-up illustration generated from the user's visible attachment as the working plate. The attachment's pixel file was unavailable in the workspace. Save the generated plate with the annotations to reproduce the same model. The illustration is a derivative working asset and is outside the source tree.

| Evidence | Result |
| --- | --- |
| Stock engine smoke | Official bundled model rendered to PNG and a 600×600, 30 fps, 72-frame H.264 clip. Decoded without error. |
| Generated avatar | 34 native PNG layers, including eleven mouth keys and four transparent control slots. Native deformation grids are assembled by the viewer. An independent spring drives the forelock; hair layers use the engine's sway. |
| Pose and facial suite | 23 stills. Nine head directions, gaze, tilt, blink, five expression controls, five vowels and an enlarged view. The views represent limited movement around the frontal drawing. |
| Fixed-step rendering | 60 Hz simulation, 30 fps captures, seed 129441. The reset neutral and backward replay each reproduced the PNG hash. |
| Motion | Head and torso sway, breathing, blink, gaze, expression and mouth runs. Logged eye openness approached zero, mouth openness ranged 0–0.731, and the forelock logged changing spring states. |
| Video output | 600×626, 30 fps, 360 H.264 frames, 12.00 s. AAC with the prior local VOICEVOX Core 0.17.1 ずんだもん style 3 sample. The timeline uses the matching phoneme JSON. Frame and audio streams fully decoded. |
| Automated tests | 41 repository Python tests, including two Keshin2D tests, and three Node timeline cases. |

### Visual review

- The frontal model holds the blonde bob, red half-lidded eyes, single forelock and white shirt. The pink inner hair is stronger than in the generated plate. The overall silhouette reads consistently across the tested directions. Narrowing the hidden upper form removed a pink protrusion visible in the first pass.
- The eyebrows and fringe show short discontinuities around some overlaps. The open-eye outline also changes slightly from the plate. Smile, blink and surprise are easy to distinguish. Anger and worry are subtler and depend on the portion of the brows visible beneath the hair.
- The five mouth stills show round and horizontal shapes with visibly different openings. Their motion is intentionally small. The sequence uses vowel timings rather than amplitude. Uppercase devoiced vowels and consonants go to the closed target. Textures cross-fade and lip geometry interpolates in the upstream engine.
- The brow, iris and eyelashes are separated. The highlight is baked into the iris. Eyes use extracted curves, and no independently authored eye-sheet keys were used. Hidden forehead/chin coverage and back hair are simple underpaint, with pixel-based reconstruction around the original mouth position. An exposed ear asset and a separately painted hairless reference are still pending.
- The test deliberately stays within a modest head angle. Full-body modeling, including shorts and clogs, plus larger facial turns, more complete hidden paint, Remotion integration and fully automatic semantic extraction across different characters are unverified. The saved model is a visually reviewed prototype.

## Setup and reproduction

Tested with Python 3.12.14, NumPy 2.3.5, Pillow 13.0.0 and opencv-python-headless 4.11.0.86. The build exercises NumPy, PNG manipulation and OpenCV Telea inpainting. The render used Node.js 24.22.3, Chromium 156.0.8078.79 and FFmpeg 7.1.5 with libx264 and drawtext. Chromium reported `WebGL 2.0` and `ANGLE … Vulkan 1.3.0 (SwiftShader Device (Subzero))`. There was no exposed GPU device or system Vulkan ICD in this Cloud session. Chromium's software Vulkan path was used. For Debian, install chromium, ffmpeg, python3-venv and fonts-noto-cjk if missing. Use Node 22+ for the built-in WebSocket and APIs, with the version above being the version tested.

From the Forge root, let `DELIVERY` point to the extracted review bundle. Set `RUN` to a workspace directory. All output subdirectories created by the builder or renderer must be initially absent.

```bash
export DELIVERY=/path/to/keshin2d-avatar
export RUN=output/keshin2d-replay
bash scripts/keshin2d/setup.sh "$RUN/setup"
PY="$RUN/setup/venv/bin/python"
UP="$RUN/setup/upstream"

node scripts/keshin2d/render.mjs "$UP" "$UP/models/kurage02" "$RUN/stock" 2.4 - quick
bash scripts/keshin2d/encode.sh "$RUN/stock/frames" "$RUN/stock.mp4"

"$PY" scripts/keshin2d/build.py "$DELIVERY/generated-waist-reference.png" \
  examples/experiments/keshin2d/sleepy-blonde.json "$RUN/model"
node scripts/keshin2d/render.mjs "$UP" "$RUN/model" "$RUN/render" 12 \
  "$DELIVERY/voice/zundamon-timing.json"
bash scripts/keshin2d/encode.sh "$RUN/render/frames" "$RUN/demo.mp4" \
  "$DELIVERY/voice/zundamon.wav"
"$PY" scripts/keshin2d/review.py "$RUN/model" "$RUN/render" "$RUN/review" --video "$RUN/demo.mp4"

PYTHONPATH=scripts "$PY" -m unittest discover -s tests -v
node scripts/keshin2d/timeline.test.mjs
```

Omit the timing JSON and WAV together to render the silent five-vowel cycle. If stopped after rendering some frames, rerun the identical render command with `KESHIN_RESUME=1`. The renderer checks a checkpoint of the engine, driver, Chromium, part images, duration and speech timing. It replays the state and reuses completed frame PNGs. To open the model interactively in a local official viewer, copy its `model.json` and `parts/` into `models/<name>/` and use the viewer URL `/?model=<name>`.

## Replace the character or drive a different animation

1. Prepare a transparent frontal waist-up PNG with both eyes visible and enough canvas for the hair and shoulders. Preserve the input. Copy the example annotations and adjust `canvas`, registration (face center x, scalp and chin y), layer polygons, ownership, mouth center and tuft pivot against the new image. Registration maps from plate coordinates to Keshin2D's model coordinates. The two `R` and `L` names are engine-relative, with character right on the viewer's left.
2. Use exclusions for visible overlaps and add hidden coverage before testing rotation. Use `--imports DIR` for individually drawn or generated plates. Their image dimensions must equal the registered canvas and their names must match `layers[].import`. The baseline uses alpha ownership rules, registered cropping and Lanczos resizing, plus limited inpaint. Review the [part-painting instructions](../examples/experiments/keshin2d/PROMPTS.md).
3. Replace or edit the independent `demo(t, voice)` state sampler in `timeline.mjs`. Return engine parameters such as `yaw`, `pitch`, `roll`, `bodyX`, `gazeX`, `gazeY`, `eyeR`, `eyeL`, `expression`, `vowel` and `mouthOpen`, with `breath` enabled or disabled, `hair` scale and `camera: [x, y, scale]`. A browser adapter applies those controls and advances the native engine. A backward seek reloads the state and replays fixed steps. The fixed seed and simulation rate are reproducible on the tested stack; cross-browser bitwise equality is untested. Remotion can consume generated frames now. An in-process integration would need to provide the same time-driven sampling and replay.
4. Inspect front and extreme head poses, eye and mouth crops, motion and the final decoded stream. Repair overlap order or landmarks before widening pose ranges. Viewer wireframes show deforming part grids, including transparent portions of textures. Mouth strip meshes drawn separately by the engine are excluded from that overlay.

## Sources and terms

- Keshin2D's pinned commit is `028bd9a61c1f65f2b73f2a41460ba01eb9221dee` from November 25, 2026. The engine and bundled illustrations/models are MIT. The included PuruPuru-derived jiggle formulas and optional MediaPipe camera modules have Apache 2.0 notices. The adapter loads the pinned avatar, keyshape and lipsync scripts from a localhost allowlist. MediaPipe was unused. The delivery bundle includes the relevant upstream notices for the stock example. [Source and notices](https://github.com/rotejin/Keshin2D/blob/028bd9a61c1f65f2b73f2a41460ba01eb9221dee/THIRD_PARTY_NOTICES.md)
- Upstream `partsgen` uses per-character prompts and specs, layered completion, eye/mouth separation and visual inspection. Its automation targets Windows and uses Codex CLI image stages and Real-ESRGAN via ncnn/Vulkan. This Linux path uses already saved PNGs and an offline registered import as its image provider boundary. One built-in image generation and file save was used in this run. Real-ESRGAN execution was deferred in favor of CPU Lanczos; Lanczos cannot recover painted detail. [Parts workflow](https://github.com/rotejin/Keshin2D/blob/028bd9a61c1f65f2b73f2a41460ba01eb9221dee/partsgen/WORKFLOW.md) · [Upscaler and terms](https://github.com/rotejin/Keshin2D/blob/028bd9a61c1f65f2b73f2a41460ba01eb9221dee/partsgen/UPSCALER.md)
- NumPy is BSD-3-Clause, Pillow is HPND and OpenCV core is Apache-2.0. Chromium/SwiftShader, Node and FFmpeg use their system packages. FFmpeg is invoked as a CLI, with an FFmpeg build providing libx264. Neither those tools nor the runtime is vendored.
- The audio and corresponding timing file reuse the repo team's locally generated clip. The credited output follows the VOICEVOX speaker terms. The working illustration and derived part PNGs were delivered privately; the implementation license does not grant rights to that artwork. [VOICEVOX terms](https://voicevox.hiroshiba.jp/term/) · [ずんだもん voice terms](https://www.zunko.jp/con_ongen_kiyaku.html)

## Next milestones

1. Register the original RGBA when its file is available. Improve hair and brow ownership and redraw occluded forehead and ear coverage. Compare a real original-to-neutral overlay.
2. Add registered eye expression sheets and fully painted occluded parts, then repeat extreme angles and high-amplitude hair motion.
3. Validate the workflow on a second hairstyle and body type. Add full-body anchors and gestures with shorts and shoes as separate layers.
4. Move a configurable project timeline and the fixed-step adapter into the production renderer when the pose suite passes. Keep the VRM and Keshin2D output profiles independent.
