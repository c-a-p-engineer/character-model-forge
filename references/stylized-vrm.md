# Four-head stylized 3D VRM

The first volumetric export uses the existing four-head reference and rig guide. It preserves the main character cues through blonde hair, pink lower hair lining, a cowlick, red irises, a light T-shirt, dark shorts and vented shoes. The geometry and colors are authored as a fixture-specific procedural design in [stylized_vrm.py](../scripts/stylized_vrm.py). The build reads the same source and joint pivots as Paper VRM. It keeps the original PNG available for comparison.

## Geometry and animation

- Closed ring meshes build the head, layered locks, clothes, limbs and shoes. Irises, highlights and facial lines follow the curved face. The material colors and face motifs are generated locally.
- The guide provides the humanoid bone positions. The arms and legs use continuous ring meshes with blended weights around the elbows and knees. Sleeves blend from chest to upper arm so the cuff follows the arm. The face uses the standard VRM `blink` preset to retract the open-eye pieces and expose the closed-lid contours. The five standard vowel expressions use independent targets on a curved mouth cavity, tongue and teeth.
- The face depth, back hair, thickness of the body and garment seams are inferred design choices. The final model uses the same VRM 1.0 skin and morph attributes as other VRM models. The review poses the model in the front illustration's stance after importing the VRM Add-on's normalized bind pose.

## Reproduce

Use Blender 4.3.2, VRM Add-on 4.10.5, Chromium with SwiftShader, FFmpeg with libx264, Pillow, Node and Noto Sans CJK. [Pinned setup, download and license notes](paper-vrm.md#reproduce) · [Dependency terms](paper-vrm.md#dependency-and-asset-terms)

```bash
npm --prefix scripts/paper_viewer ci --ignore-scripts
addon=output/paper-addons/VRM_Addon_for_Blender-4_10_5.zip
bash scripts/run_paper_vrm.sh "$addon" output/paper-for-stylized-comparison --joints
bash scripts/run_stylized_vrm.sh "$addon" output/stylized-four-head \
  output/paper-for-stylized-comparison/front.png
```

For the voiced review, generate a local VOICEVOX PCM WAV and phoneme timing file with the [existing motion guide](motion-suite.md#run-on-codex-cloud). Use the original sample, normal style ID 3, to exercise all five vowels. The runner reads `zundamon.wav` and `zundamon-timing.json` from the supplied directory.

```bash
bash scripts/run_stylized_vrm.sh "$addon" output/stylized-voicevox \
  output/paper-for-stylized-comparison/front.png \
  --previous-front output/stylized-four-head/front.png \
  --voice output/narrated-suite-voice
```

For an exact comparison with this pass, provide the earlier render from revision `b3882d9` via `--previous-front`. The voice and comparison inputs are optional. Use fresh output directories. The VRM Add-on ZIP is hash-verified before unpacking. Chromium's independent renderer uses loopback to read the local verification page and exported VRM. The Blender build, rendering and video encode run on CPU without paid APIs or GitHub Actions.

| Output | Contents |
| --- | --- |
| `stylized-avatar.vrm` | Volumetric, skinned VRM 1.0 model |
| `stylized-avatar.blend` | Editable Blender scene with procedural meshes and shape keys saved as scene data |
| `comparison.png` | Aligned original, optional Paper VRM and previous 3D, and current 3D front |
| `view-poses.png` | Four viewing angles and four full-body pose checks |
| `blink-comparison.png`, `visemes.png` | Open and closed eyes, plus neutral and five vowel poses from the independent renderer |
| `stylized-motion.mp4` | Labeled 360° turn, shoulder, elbow, knee, head turn and blink, with a voiced lip-sync chapter when voice files are supplied |
| `stylized-export.json`, `stylized-viewer.json`, `report.json` | Export metadata, viewer probes and image/video measurements |

## Verification and iteration

The first render showed intersections between the shirt hem and shorts and red pixels along the closed eye. The second pass separated the garment hem from the shorts volumes, added rear locks and replaced the compressed red eye stripe with a dark, curved closed eyelid. The alignment-based front silhouette IoU stayed around 0.86. Mean absolute RGB error on the common background dropped from 9.54 to 9.07 on a 0–255 scale.

The initial prototype has 17 humanoid bone assignments, 16 blink morph bindings and 58,912 triangles in a 1.55 MB VRM. The embedded glTF and VRM chunks passed the same published schemas used for [Paper VRM](paper-joints.md#verified-results). The exported skin weight sum error was below 0.00001. Three-vrm 3.6.0 / Three.js 0.180.0 loaded the real VRM and detected skinned-vertex movement with the shoulder, elbow, knee and head controls. It measured the elbow with the shoulder held at the same angle on both renders. The right-facing side silhouette measured 154 pixels wide versus 238 px at the front. All 174 frames decoded from the 18 fps video. All 150 full-body frames passed the clipping check. The blink chapter deliberately uses a close camera. The initial end-to-end build took about 39 seconds on Codex Cloud with three CPU cores and SwiftShader.

The fixture-specific coordinates cover one character and one proportion. The frontal shapes are stylized, and fine clothing folds, fingers and hair motion are simplified. Compare longer poses and independently retargeted motion before claiming general support. The remaining work includes more sharply defined bang silhouettes, detailed clothing geometry, and smoother transitions between vowel shapes. Blender, the VRM Add-on and renderer dependency licenses are unchanged. Existing source and avatar usage terms continue to apply.

## Front refinement and VOICEVOX

The revised frontal silhouette uses tapered bangs and an outer lash tip, with a narrower iris inside a wider eye aperture. Shading strips follow the exact front surface of the T-shirt, using the same skin weights as the shirt. The original, Paper VRM and prior stylized output are included in the comparison. The front silhouette IoU moved from 0.861 to 0.860. The mean absolute RGB error dropped from 9.07 to 8.97 on the shared background. The visible changes are concentrated in the facial and clothing details.

The independent viewer checks that each of `aa`, `ih`, `ou`, `ee` and `oh` activates three morph bindings, yields a distinct render and returns to neutral. The speech chapter uses the same phoneme lookup as the Paper VRM player. It records the mouth selected for each frame and requires all five vowels and neutral frames before and after speech. Phonemes select one vowel at a time.

FFmpeg adds the source WAV at the video frame clock's 10-second mark and writes a credited AAC track. The first sustained voice energy in the decoded track is checked against the source onset plus that offset. Both the expected and decoded onsets measured 10.20 s in the rendered demo. The voiced demo is 278 frames at 18 fps, about 15.4 seconds, including 150 unclipped full-body frames. VOICEVOX:ずんだもん appears on the speech chapter. [Voice usage guidelines](https://www.zunko.jp/con_ongen_kiyaku.html)

## Four-head detail pass from the front diagrams

The user's color-coded part diagram identifies the sleeves, elbows, wrists, knees, feet, hair and neck. The displayed skeleton supplied the new front-view joint anchors. The [detail guide](../examples/fixtures/blonde-red-eyes/rig-4heads-detail.json) records the visually transcribed landmarks in the diagram's 1024 × 1536 coordinate system. The original fixture PNG supplies the appearance reference. Depth, the backs of the shoes and hair, and the positions of individual knuckles are reconstructed design choices. The original pasted diagram files remain pending.

The rig now maps both shoulder controls and all 30 standard VRM finger joints. The hands have separate skinned finger volumes. The wrist and ankle blend to their distal controls. The sleeve opening is a closed mesh with inner and outer walls and a finished rim. The rear hair and nape lining have separate volumes, and three weighted joints move the cowlick. The viewer explicitly poses the hair joints for the motion check.

Replay the current build with an earlier front render supplied for comparison.

```bash
addon=output/paper-addons/VRM_Addon_for_Blender-4_10_5.zip
bash scripts/run_stylized_vrm.sh "$addon" output/stylized-four-head-detail \
  --previous-front output/stylized-voicevox/front.png \
  --voice output/narrated-suite-voice
```

The same runner emits the VRM, editable Blender file, full-body angle and pose sheet, prior/current front comparison, hand and hair close-ups, and a voiced movement video. In the independent viewer, finger flexion displaces skinned vertices with a stationary wrist anchor. The wrist probe displaces the distal arm even with the forearm held still. The hair test drives the middle and tip joints and checks that vertices return to neutral. Blink and the five vowel expressions are included in the same validation pass.

The next review should compare the profile and nape against side and rear drawings, if available, and inspect finger-to-palm contact at deeper flexion. Dynamic hair physics and whole-mesh collision checks are open.

The final file has 49 humanoid assignments, 65,848 triangles and a size of 1.79 MB. The aligned frontal silhouette improved from 0.860 to 0.869 IoU against the source. The right index mesh moved by up to 28 mm in the finger pose and the distal arm moved by up to 13 mm in the independent wrist test. The cowlick moved by up to 58 mm. All sampled meshes returned to their neutral positions. Khronos glTF Validator reported zero errors and warnings, and the VRM 1.0 extension validated against the published schema. The 18.22 s video decoded all 328 frames, with no clipping in the 150 full-body frames. The decoded VOICEVOX onset measured 12.98 s.

## Source likeness and denser meshes

This four-head pass fits a more gradual cheek and chin profile, adds pointed flyaway volumes, and increases resolution around the curved head, the individual hair locks, the shirt and the sleeve rims. The eyes use color and ink from two regions of the original PNG, mapped onto small skinned curved surfaces. Their blink targets retract them into the head while the closed lids appear. Side and back remain modeled volumes. The neck, hands, finger joints, and five vowel expressions from the detail pass remain in the export.

The source colors for hair and garments are baked into vertex colors on the existing 3D surfaces. A front-facing mask limits the projection by surface angle and by local material palette. The transfer keeps compatible highlights, shirt shadows and cloth colors across the front. The color fades into authored materials toward the sides. The first candidate kept stronger front ink and achieved 7.58 mean absolute RGB error against the aligned PNG. The held-out inspection showed broken ink fragments where the front drawing and the mesh contours did not align on the hair and shorts. The final candidate reduces those fragments by rejecting out-of-palette tones and softening the transition.

| Aligned front metric | Previous 3D detail pass | Source likeness pass |
| --- | ---: | ---: |
| Absolute RGB error on the common background, 0–255 scale | 8.67 | 7.90 |
| Silhouette IoU | 0.8686 | 0.8681 |
| Exported triangles | 65,848 | 156,148 |
| VRM bytes | 1,793,848 | 4,505,688 |

The RGB error fell by 8.9% relative to the previous detail pass. The frontal silhouette score stayed near 0.868. The final model retains 49 humanoid mappings. Khronos glTF Validator found zero errors and warnings. The VRM 1.0 extension passed the published schema. The exported file includes 24 vertex-painted primitives and two embedded eye textures. The depth and rear silhouette are inferred from front reference material.

```bash
addon=output/paper-addons/VRM_Addon_for_Blender-4_10_5.zip
bash scripts/run_stylized_vrm.sh "$addon" output/stylized-original-fit \
  --previous-front output/stylized-four-head-detail/front.png \
  --voice output/narrated-suite-voice
```

Use `head-comparison.png` for the source and before/after head crop, `comparison.png` for their full silhouettes, and `view-poses.png` for the side, back and animated controls. For an exact before/after comparison, generate the previous image from Git revision `1573ec5`.

The voiced run decoded all 328 frames (18.22 s). All 150 full-body frames passed the clipping check. The independent viewer exercised turn, wrist, fingers, cowlick, blink and the five speech vowels, and the decoded voice began at 12.98 s. The two eye textures are packed into the editable Blender file.
