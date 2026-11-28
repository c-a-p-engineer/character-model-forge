# Four-head Paper VRM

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
| `paper-avatar.vrm` | Embedded textures, 29 skinned mesh surfaces and 17 humanoid assignments. |
| `export.json`, `viewer.json` | Source hash, source joint positions, viewer details, reference-stance angles and deformation checks. |
| `comparison.png` | PNG rig reference, VRM reference stance, VRM default bind pose, left/right 15° and wave. |
| `paper-motion.mp4` | Four-second, silent verification clip. Front to oblique, head tilt and hand wave. |
| `report.json` | Export statistics, viewer evidence, image comparison and decoded video metadata. |

## Verified result and limits

Three.js 0.180.0 and three-vrm 3.6.0 independently loaded the VRM and found 29 skinned meshes using Chromium CPU rendering. Applying the normalized humanoid controls displaced an actual head vertex by about 0.059 m and hand vertex by about 0.357 m, then returned both to their original positions. The encoded MP4 decoded all 60 frames at 15 fps. The embedded glTF JSON and VRMC_vrm extension also validated against the published schemas. [glTF schema revision](https://github.com/KhronosGroup/glTF/tree/da88a3bbbe168cc728eddf71fa5e1915cc2c0629/specification/2.0/schema) · [VRM schema revision](https://github.com/vrm-c/vrm-specification/tree/94e82dd346fa6cf0337c4421728640e5252dd38e/specification/VRMC_vrm-1.0/schema)

The Add-on moves the arms and legs into its normalized bind pose when exporting. This exports as the normal default model stance. The review viewer restores the reference arm and leg directions using the joint positions in `export.json`. Aligning both sets of joints and keeping the inferred joint caps behind the main planes raised the front silhouette IoU from 0.819 in the bind pose to 0.996 in the restored stance. The final mean absolute RGB difference is 1.57 on the common background (0–255 scale). Thin seams can remain in a moved joint or angled view.

This prototype is for one fixture and the tested front and ±15° range. The model's geometry is planar and expressions, speech, profile and rear views remain future work. The existing narrated 2D suite is saved independently.

## Dependency and asset terms

The VRM Add-on release is dual licensed under MIT or GPL-3.0-or-later. Three.js and three-vrm use the MIT license. Blender, Chromium, FFmpeg and Pillow run as local tools. Their binaries and the Add-on ZIP stay outside the repository. The owner-supplied fixture terms continue to govern its use, and the VRM metadata restricts use to separately licensed people and disallows redistribution. [VRM Add-on release](https://github.com/saturday06/VRM-Addon-for-Blender/releases/tag/v4.10.5) · [three-vrm](https://github.com/pixiv/three-vrm) · [three.js](https://github.com/mrdoob/three.js) · [Fixture notes](../examples/fixtures/blonde-red-eyes/README.md)
