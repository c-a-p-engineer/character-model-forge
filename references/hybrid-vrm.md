# Hybrid VRM from a guided illustration

Character Model Forge now has three separate approaches. Paper preserves the planar source artwork. Hybrid retains that front and adds articulated relief. The existing [stylized 3D prototype](stylized-vrm.md) is volumetric and uses a fixture-specific design. This milestone generalizes Hybrid to compatible rig guides.

## Algorithm

The input is an RGBA illustration and a [v1 guide](rigging.md) with part masks, joint anchors and expression regions. The guide can describe a new design or proportion. The generator uses the existing Paper UVs and humanoid rig, normalizes the source canvas to 1.6 m and adds rows across the head region. It interpolates the guided shoulder, elbow, wrist, hip, knee and ankle weights across the volume. The loader exports and poses the same normalized humanoid assignments.

`hybrid_geometry.py` estimates distance to the contour on an image pyramid level capped at 256 px. Repeated mask erosion yields a CPU-only approximation of inward distance. It subdivides the existing topology, clips triangles to the inset alpha contour and welds shared intersections by edge index. The inward distance gives the backing a tapered cross-section. Front and rear caps share weights and connect at their boundaries. This preserves source texture and clothing marks on the visible front and avoids flattening the elbows into disconnected panels.

`hybrid_vrm.py` samples opaque source colors to infer the hidden side and back. In the head zone it uses the crown swatch so the rear does not show the facial features mirrored. The shape is a relief with an inferred color field. Hidden facial depth, hair direction and clothing layers remain unconstrained. Unlit gives the closest front match in this run. The optional standard MToon extension shades the backing and uses narrower outlines on the limbs. Both preserve the illustrated face material.

## Replay

Install the existing headless Blender, VRM Add-on, Chromium, FFmpeg and viewer dependencies. The same ZIP hash is required as in [Paper VRM setup](paper-vrm.md#reproduce). Generated assets stay outside Git.

```bash
addon=output/paper-addons/VRM_Addon_for_Blender-4_10_5.zip
guide="$PWD/examples/fixtures/blonde-red-eyes/rig-4heads.json"
bash scripts/run_paper_vrm.sh "$addon" output/paper-baseline --rig "$guide" --joints
bash scripts/run_paper_vrm.sh "$addon" output/hybrid-demo --rig "$guide" --joints --profile hybrid
bash scripts/run_paper_vrm.sh "$addon" output/hybrid-toon --rig "$guide" --joints --profile hybrid --shading mtoon

/usr/bin/python3 examples/fixtures/synthetic-hoodie/generate.py output/hoodie-input
bash scripts/run_paper_vrm.sh "$addon" output/hybrid-hoodie --rig output/hoodie-input/guide.json --profile hybrid --joints

/usr/bin/python3 scripts/hybrid_review.py output/paper-baseline output/hybrid-demo \
  output/hybrid-comparison --mtoon output/hybrid-toon --portrait \
  --source examples/fixtures/blonde-red-eyes/blonde-red-eyes-4heads.png
```

The output is called `paper-avatar.vrm` for compatibility with the existing command and viewer. `export.json` identifies the profile, source digest, material mode and topology checks. The default usage restrictions from the original fixture carry into Hybrid. Only apply `--metadata RIGHTS.json` using permission and attribution values supplied by the rights holder. The optional rights fields are enumerated by the exporter.

To include a synchronized VOICEVOX chapter, prepare the two local sample files using the [speech setup](motion-suite.md#run-on-codex-cloud). Use a fresh comparison output path.

```bash
mkdir output/hybrid-speech
cp output/hybrid-demo/{paper-avatar.vrm,export.json} output/hybrid-speech/
node scripts/paper_viewer/verify.mjs output/hybrid-speech output/narrated-suite-voice --speech-only
/usr/bin/python3 scripts/hybrid_review.py output/paper-baseline output/hybrid-demo \
  output/hybrid-voiced-comparison --portrait --voice-review output/hybrid-speech \
  --voice-wav output/narrated-suite-voice/zundamon.wav
```

The optional [Khronos glTF Validator](https://github.com/KhronosGroup/glTF-Validator) was tested at npm version `2.0.0-dev.3.10`, Apache-2.0. The project does not vendor it.

```bash
npm install --prefix output/validator --ignore-scripts --save-exact gltf-validator@2.0.0-dev.3.10
node scripts/validate_vrm_glb.mjs output/validator/node_modules/gltf-validator \
  output/hybrid-demo/paper-avatar.vrm output/hybrid-demo/gltf-validator.json
```

## Observed results

The suite compares the neutral view with the reconstructed guide image. Passing `--source` also records a direct comparison with the original PNG.

| Input and profile | Neutral silhouette IoU | VRM bytes | Decoded pose frames | Frames clipped |
| --- | ---: | ---: | ---: | ---: |
| Four-head Paper baseline | 0.9961 | 876,644 | 156 | 0 |
| Two-head Hybrid | 0.9884 | 1,985,244 | 156 | 0 |
| Four-head Hybrid | 0.9916 | 2,274,156 | 156 | 0 |
| Six-head Hybrid | 0.9923 | 1,587,744 | 156 | 0 |
| Synthetic hoodie, short teal hair and glasses | 0.9958 | 951,788 | 156 | 0 |
| Four-head Hybrid / MToon | 0.9901 | 2,276,008 | 156 | 0 |

The separate synthetic design was generated independently from the original fixture. Its first pose check exposed two assumptions in the viewer. A coarse head mesh undersampled vertex motion on a smaller head, and a fixed camera cut 57 frames on its narrower canvas. The revised head grid and camera fit from the arm chain resolved these two problems. A scale regression test also exposed excess depth on small textures. The fixed 256 px working grid now gives the same normalized depth at the three tested image sizes. The guide and test illustration generator are versioned in Git.

The four-head quarter-turn render shows a width of 53 px with relief, compared with 0 px for the same exact 90° turn in Paper. The frontal RGB error was 1.663 with relief versus 1.647 for Paper. Surface quality remains best viewed from the front and moderate angles. The 135° elbow probe lost 22.1% local coverage in Hybrid versus 23.0% for Paper. The compression is still visible. The 90° elbow reading moved from 1.9% to 1.3%. These are alpha coverage cues, including projection and occlusion.

The four-head Blender GLB exporter logged 0.15 s for the saved Paper baseline and 0.90 s for Hybrid. The observed runs used a shared CPU environment. These times cover the export stage only. The new volume raises the model from 2,464 to 45,576 triangles. All five backing surfaces passed the checks for open or nonmanifold edges, consistent winding, zero-area faces and duplicate positions before export. The maximum weight-sum error in the four-head export was 0.000000030. Self-intersections and mesh-to-mesh clothing contact remain unmeasured.

A fresh run of the Paper default reproduced the exact baseline front scores and an empty ankle-gap region. Khronos reported zero glTF errors and warnings for the four Hybrid inputs and MToon variant. VRM and MToon extension objects also passed the published schemas. The independent viewer exercised humanoid motion, hair articulation, eight expression bindings and the existing 12 pose cases. The full narrated review timed out under concurrent CPU runs. The speech-only path rendered all five vowels directly from the final Hybrid output and completed the portrait video.

The portrait comparison fully decoded at 1080 × 1920, 30 fps, H.264/AAC, 785 frames and 26.17 seconds. It includes stacked views of the two profiles, joint close-ups, blink and expression samples, and a VOICEVOX:ずんだもん chapter. The video resamples the captured pose and speech cadence to 30 fps. Measured loudness was −16.8 LUFS with a −1.5 dB true peak. [Voice and dependency terms](motion-suite.md#run-on-codex-cloud)

## Next acceptance gates

1. Reduce the 135° elbow fold using a joint-local volume constraint. Measure triangle inversion and clothing-to-body intersection on the 3D surface and review same-angle crops. Keep a visibly improved candidate and the full suite across every test fixture.
2. Add automatic landmark and part proposals for PNG-only input and report ambiguous associations before export. Add long hair, twin-tails, skirts and wider body/style variation with verified fixture rights. Hair grouping, Spring Bone and collisions need their own geometric tests.
3. Implement the remaining VRM presets, composite expression and lip-sync tests, and reusable depth-axis and finger motion. Add distinct clothing volumes, finger bones and reusable full-3D generation when the segmentation and mesh checks can support them.
