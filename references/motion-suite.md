# Full-body motion and speech regression suite

The [four-head suite configuration](../examples/fixtures/blonde-red-eyes/motion-suite.json) is a reusable list of named segments. The whole character stays in frame throughout. Tests cover idle and head tilt, two blinks, horizontal gaze, sway of the top hair tuft, screen-left and screen-right hand waves, alternating knee and ankle motion, and a final spoken lip-sync segment.

## Run on Codex Cloud

Use the tested Python and FFmpeg versions in [the setup guide](../README.md). Install Noto Sans CJK or set `--font` to a local Japanese font. Use new output directories for each run.

To synthesize the sample, use a Python environment with the [official VOICEVOX Core 0.17.1 wheel](https://github.com/VOICEVOX/voicevox_core/releases/tag/0.17.1). Set these paths to the official CPU ONNX Runtime 1.17.3 library, the Open JTalk 1.11 dictionary directory and the [official 0.vvm talk model](https://github.com/VOICEVOX/voicevox_vvm/releases/tag/0.17.1). The test used Debian's Open JTalk NAIST dictionary package 1.11-5. The variables below point to those local files. Synthesis is CPU-only and local.

```bash
"$voicevox_python" scripts/voicevox_sample.py \
  "$voicevox_onnx_library" "$open_jtalk_dictionary" "$voicevox_model" output/suite-voice \
  --suite examples/fixtures/blonde-red-eyes/motion-suite.json

/usr/bin/python3 scripts/motion_suite.py \
  examples/fixtures/blonde-red-eyes/rig-4heads.json \
  examples/fixtures/blonde-red-eyes/motion-suite.json \
  output/suite-voice/zundamon.wav output/suite-voice/zundamon-timing.json \
  output/full-body-suite --narration output/suite-voice/narration
```

An existing PCM WAV and matching phoneme JSON can be supplied directly. The timing file specifies `text`, `credit`, `duration_seconds`, and `phonemes` with `phoneme`, `start` and `end` in seconds relative to the audio. The scene header displays its number and name. Optional narration reads each scene’s `announce` text at its start while the model holds neutral. The motion then runs for its configured duration. The final speech sample starts after its announcement and has its own synchronized mouth motion. With narration enabled, the speech credit is visible throughout. The bundled configuration uses VOICEVOX:ずんだもん, normal style ID 3. [Audio usage guidelines](https://www.zunko.jp/con_ongen_kiyaku.html)

The same configuration and audio work for the two- and six-head fixtures. Pass `rig-2heads.json` or `rig-6heads.json` from the fixture directory as the guide and use a separate output directory. Each illustration has its own masks, pivots and expression geometry.

## Add a motion case

Add a unique scene ID, label, duration and ordered keyframes. Use `angles` for rig parts and 0–1 values for `blink` and `mouth`, and −1 to +1 for horizontal `gaze` on rigs with an eye aperture guide. Original eye colors and marks are warped within the eyelid outline. Center gaze uses the original image. Unspecified controls are released to neutral at that key. Keep the `speech` case last and give it a lead and tail in seconds. The runner aligns the PCM offset and phoneme timeline on the same frame clock. The current model uses one open shape and one closed shape.

The runner rebuilds the editable model, compares neutral appearance, and measures joint loss, stray components and clipping on every frame. Each requested control must cause a visible rendered difference at its sampled peak. Passing cases end in a verified `motion-suite.mp4` with decoded H.264 and AAC streams. See `poses.png` for representative stills and `report.json` for per-scene timings and results.

Hair motion is currently limited to the individually rigged top tuft. Bangs and side hair follow the head. The foot test exercises alternating bends in place. Full gait and audio-driven viseme shapes can be added as separate cases once supported. The original PNG remains immutable.

## Proportion check

The two- and six-head guides each passed the shared eight-scene narrated run at 24 fps and 769 frames. Both neutral composites matched the reference alpha and RGB comparison exactly. The two-head guide initially touched the top edge for one frame during the hair test. Moving the tuft pivot to its visible root cleared the edge across the full run. The six-head rig had a peak joint-probe loss of 7.1% around the hair tuft, within the 12% suite threshold. Both finished with zero clipped frames and verified audio. The tests also exercise each fixture's neutral, gaze, limb transforms and hair at both extremes.

## Volumetric VRM 1.0 walk and run

Run `python scripts/vrma_gait.py avatar.vrm walk Walk.vrma` and repeat with `run Run.vrma`. The generator reads the avatar's humanoid rest transforms and uses NumPy and SciPy to solve two-bone leg IK. The original rotations, forward knee pole, pelvis rotation and lateral shift are accounted for before recording normalized rotations. An in-place clip carries its cycle duration, support fraction and intended forward speed in animation extras. To move through the scene, translate the avatar root forward at that speed. Scale the speed with the avatar if the scene uses different units. Test another avatar's contacts after retargeting, since equal hip height does not guarantee equal segment lengths. [VRMA retargeting specification](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm_animation-1.0/how_to_transform_human_pose.md)

- Use `python -m unittest discover -s tests -p test_vrma_gait.py` to reconstruct each planted interval from the serialized keys. Limit unreachable targets by leaving sufficient hip clearance at the extremes. Inspect shoulders, arm opposition and the swing leg in front and three-quarter views. [Walk-cycle posing](https://www.animationmentor.com/blog/tutorial-animating-human-walk-cycle/)
- Play both clips on both avatar revisions in three-vrm-animation. At fixed simulation time, measure ankle displacement after subtracting treadmill travel, plus the actual skinned sole height. Keep flight and support separate. If the old clip has no specified travel speed, label any assumed comparison speed explicitly.
- For a colored speck on layered clothing, keep a copy of the failing view and record the first two surface hits on a pixel ray. Repeat immediately outside the speck. Confirm the implicated primitive with a flat ID pass, a visibility toggle, and the original MToon and outline-disabled views. Refine inner clearance and retest shoulder roll, full arm raise, deep elbow flexion and gait. Count exposed pixels only within an explicitly defined ID pass and report the sampled poses and resolution.
- Report Spring Bone finite checks, peak frame-to-frame rotation and sampled skinned surfaces separately from visual judgements. Numerical stability alone cannot establish appealing secondary motion or guarantee absence of collisions in other tracking apps.
