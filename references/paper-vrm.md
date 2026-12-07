# Four-head Paper VRM

This page records the original four-head prototype and its narrated review. The current exporter defaults to the [continuous joint backend](paper-joints.md). Add `--legacy` to reproduce the mesh counts and measurements below.

The four-head prototype exports the existing PNG rig as **VRM 1.0**. The Blender exporter builds an armature from the source guide and puts each texture on a weighted quad. Image X maps to Blender X, image Y maps down along Blender Z, and layer rank separates surfaces along Blender Y. Viewer screen-left limbs map to the character's anatomical right. The material uses unlit color and alpha masking. Matching each joint texture to the source silhouette keeps the underpaint behind the visible parts.

## Reproduce

Tested on Codex Cloud x86-64 using Blender 4.3.2 with Pillow 11.1.0, VRM Add-on 4.10.5, Node 24.22.3, Chromium 156 with SwiftShader, and FFmpeg 7.1.5 with libx264. The verifier uses a temporary localhost server with a headless browser. If the command sandbox blocks loopback, use the Cloud network-enabled command setting. The browser profile is temporary and loads local code and the local exported model.

```bash
mkdir -p output/paper-addons
curl --fail --location \
  https://github.com/saturday06/VRM-Addon-for-Blender/releases/download/v4.10.5/VRM_Addon_for_Blender-4_10_5.zip \
  -o output/paper-addons/VRM_Addon_for_Blender-4_10_5.zip
npm --prefix scripts/paper_viewer ci --ignore-scripts
bash scripts/run_paper_vrm.sh \
  output/paper-addons/VRM_Addon_for_Blender-4_10_5.zip output/paper-vrm-four-head
```

Use a new output path for each run. The script checks the official ZIP against SHA-256 `f305700eac4d48340c2845cdcad18964335760e4df4171a8f734daa4502a9479`, builds the four-head PNG input, exports through Blender, opens the resulting VRM in the separate browser implementation and encodes the verification video. Only the setup downloads require network access outside the machine. Viewer package versions and integrity entries are in [package-lock.json](../scripts/paper_viewer/package-lock.json).

| Output | Contents |
| --- | --- |
| `paper-avatar.vrm` | Embedded textures, 37 skinned mesh surfaces, 17 humanoid assignments, three additional tuft bones and eight expression presets. |
| `export.json`, `viewer.json` | Source hash, source joint positions, viewer details, reference-stance angles and deformation checks. |
| `comparison.png` | PNG rig reference, VRM reference stance, VRM default bind pose, left/right 15° and wave. |
| `paper-motion.mp4` | Verification clip. The two-argument command makes the four-second silent geometry review. Add a voice directory for the full-body, expression, speech and turn review. |
| `expressions.png` | Viewer-rendered samples of the eight supported expression presets. |
| `hair-comparison.png`, `hair-detail.mp4` | Independent root, middle and tip poses, and a close-up of the animated tuft in the audio-enabled review. |
| `report.json` | Export statistics, viewer evidence, image comparison and decoded video metadata. |

## Verified result and limits

Three.js 0.180.0 and three-vrm 3.6.0 independently loaded the VRM and found 37 skinned meshes using Chromium CPU rendering. Applying the normalized humanoid controls displaced an actual head vertex by about 0.059 m and hand vertex by about 0.404 m, then returned both to their original positions. The original short geometry review uses 60 frames at 15 fps. The embedded glTF JSON and VRMC_vrm extension also validated against the published schemas. [glTF schema revision](https://github.com/KhronosGroup/glTF/tree/da88a3bbbe168cc728eddf71fa5e1915cc2c0629/specification/2.0/schema) · [VRM schema revision](https://github.com/vrm-c/vrm-specification/tree/94e82dd346fa6cf0337c4421728640e5252dd38e/specification/VRMC_vrm-1.0/schema)

The Add-on moves the arms and legs into its normalized bind pose when exporting. This exports as the normal default model stance. The review viewer restores the reference arm and leg directions using the joint positions in `export.json`. Aligning both sets of joints and keeping the inferred joint caps behind the main planes raised the front silhouette IoU from 0.819 in the bind pose to 0.996 in the restored stance. The final mean absolute RGB difference is 1.57 on the common background (0–255 scale). Thin seams can remain in a moved joint or angled view.

This prototype covers one fixture. Front and ±15° retain the main illustrated surfaces. The full turn illustrates how the planar profile becomes very thin and how the reverse shows the mirrored front textures. A volumetric profile and rear artwork remain future work. The existing narrated 2D suite is saved independently.

## Full-body and speech review

Reuse `zundamon.wav` and `zundamon-timing.json` from the [saved baseline](baseline.md) or generate them using the [motion guide](motion-suite.md). Supply the directory containing those two files as the optional third argument.

```bash
bash scripts/run_paper_vrm.sh \
  output/paper-addons/VRM_Addon_for_Blender-4_10_5.zip output/paper-vrm-motion \
  output/suite-voice
```

The audio-enabled review is 436 frames at 24 fps, about 18.2 seconds. It demonstrates simultaneous head, torso, hand and leg movement, then the three-bone tuft bend, smile, surprise and blinking, speech with five vowel shapes, and one 360° root rotation. The tuft is shown from 3.00 to 5.75 seconds. The Japanese sample starts at 9.30 seconds. The turn starts at 14.67 seconds. The first and last render of the turn match. At 0°, 90°, 180°, 270° and 360° the measured silhouette widths are approximately 282, 8, 282, 7 and 282 pixels. The video checks the result from the loaded VRM. Its motion sequence is defined in the review viewer.

The standard VRM expressions `blink`, `happy`, `surprised`, `aa`, `ih`, `ou`, `ee` and `oh` use skinned face overlay planes with binary shape keys. The viewer verified that each preset activates a morph target and changes the image. It also verified displacement of actual skinned vertices on the head, torso, both hands and both feet in one pose. The demo selects one vowel at a time from the VOICEVOX phoneme timing. The voice credit is `VOICEVOX:ずんだもん`. [Audio usage guidelines](https://www.zunko.jp/con_ongen_kiyaku.html)

## Tuft rig detail

The four-head cowlick uses the existing PNG texture on a 16 × 10 quad grid with 187 vertices. Three connected bones follow the visible arc from the base through the middle to the tip. Each vertex is weighted to its nearest segment on the annotated curve, with linear blending between adjacent bones along the curve. The CPU viewer reported 71 vertices with nontrivial weights on two bones. It also verified actual skin deformation from each bone in isolation and zero displacement of root-only vertices when only the tip bends. The review animates the three controls with staggered timing, giving the tip a delayed follow-through. The existing 2D rig keeps its own configuration.

## Shoulder and texture corrections

The upper-arm bones start at the visible shoulders, above the earlier cutout pivots at the sleeve openings. The shirt is subdivided into a 48 × 56 grid. Its cuffs follow their respective upper-arm bones, and weights blend back to the chest along the shoulder and underarm. The hidden cuff fill follows the upper arm as well. The viewer moves each arm independently and checks that the corresponding cuff vertices move while the chest sample stays in place. In the current export the measured cuff movement is 43–44 mm per side, with zero displacement at the chest sample.

Texture samplers clamp at the tile edges. The former repeat sampler could pull opaque shirt pixels from the opposite texture edge and draw a thin line between the ankles. In the restored front view, the reference-empty ankle crop had 28 nontransparent pixels before correction. The replay now requires zero in that crop.

## Dependency and asset terms

The VRM Add-on release is dual licensed under MIT or GPL-3.0-or-later. Three.js and three-vrm use the MIT license. Blender, Chromium, FFmpeg and Pillow run as local tools. Their binaries and the Add-on ZIP stay outside the repository. The owner-supplied fixture terms continue to govern its use, and new VRM exports restrict avatar use to the authors and disallow redistribution. Previous exports are not changed automatically. For custom rigs use `--author NAME` (repeat for co-authors). [VRM Add-on release](https://github.com/saturday06/VRM-Addon-for-Blender/releases/tag/v4.10.5) · [three-vrm](https://github.com/pixiv/three-vrm) · [three.js](https://github.com/mrdoob/three.js) · [Fixture notes](../examples/fixtures/blonde-red-eyes/README.md)
