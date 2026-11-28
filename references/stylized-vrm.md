# Four-head stylized 3D VRM

The first volumetric export uses the existing four-head reference and rig guide. It preserves the main character cues through blonde hair, pink lower hair lining, a cowlick, red irises, a light T-shirt, dark shorts and vented shoes. The geometry and colors are authored as a fixture-specific procedural design in [stylized_vrm.py](../scripts/stylized_vrm.py). The build reads the same source and joint pivots as Paper VRM. It keeps the original PNG available for comparison.

## Geometry and animation

- Closed ring meshes build the head, layered locks, clothes, limbs and shoes. Irises, highlights and facial lines follow the curved face. The material colors and face motifs are generated locally.
- The guide provides the humanoid bone positions. The arms and legs use continuous ring meshes with blended weights around the elbows and knees. Sleeves blend from chest to upper arm so the cuff follows the arm. The face uses the standard VRM `blink` preset to retract the open-eye pieces and expose the closed-lid contours.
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

The Paper VRM render argument is optional. Use fresh output directories. The VRM Add-on ZIP is hash-verified before unpacking. Chromium's independent renderer uses loopback to read the local verification page and exported VRM. The Blender build, rendering and video encode run on CPU without paid APIs or GitHub Actions.

| Output | Contents |
| --- | --- |
| `stylized-avatar.vrm` | Volumetric, skinned VRM 1.0 model |
| `stylized-avatar.blend` | Editable Blender scene with procedural meshes and shape keys saved as scene data |
| `comparison.png` | Aligned original, optional Paper VRM, and 3D front |
| `view-poses.png` | Four viewing angles and four full-body pose checks |
| `blink-comparison.png` | Open and closed eye comparison from the independent renderer |
| `stylized-motion.mp4` | Labeled 360° turn, shoulder, elbow, knee, head turn and blink |
| `stylized-export.json`, `stylized-viewer.json`, `report.json` | Export metadata, viewer probes and image/video measurements |

## Verification and iteration

The first render showed intersections between the shirt hem and shorts and red pixels along the closed eye. The second pass separated the garment hem from the shorts volumes, added rear locks and replaced the compressed red eye stripe with a dark, curved closed eyelid. The alignment-based front silhouette IoU stayed around 0.86. Mean absolute RGB error on the common background dropped from 9.54 to 9.07 on a 0–255 scale.

The final export has 17 humanoid bone assignments, 16 blink morph bindings and 58,912 triangles in a 1.55 MB VRM. The embedded glTF and VRM chunks passed the same published schemas used for [Paper VRM](paper-joints.md#verified-results). The exported skin weight sum error was below 0.00001. Three-vrm 3.6.0 / Three.js 0.180.0 loaded the real VRM and detected skinned-vertex movement with the shoulder, elbow, knee and head controls. It measured the elbow with the shoulder held at the same angle on both renders. The right-facing side silhouette measured 154 pixels wide versus 238 px at the front. All 174 frames decoded from the 18 fps video. All 150 full-body frames passed the clipping check. The blink chapter deliberately uses a close camera. The final end-to-end build took about 39 seconds on Codex Cloud with three CPU cores and SwiftShader.

The fixture-specific coordinates cover one character and one proportion. The frontal shapes are stylized, and fine clothing folds, fingers and hair motion are simplified. Compare longer poses and independently retargeted motion before claiming general support. The next refinement should improve the bangs, eye silhouette and T-shirt shape against the front reference, followed by standard vowel expressions and speech verification. Blender, the VRM Add-on and renderer dependency licenses are unchanged. Existing source and avatar usage terms continue to apply.
