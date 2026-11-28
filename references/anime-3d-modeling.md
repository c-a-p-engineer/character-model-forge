# Anime VRM quality study

## Reference assets and transferable decisions

The official [VRM specification sample directory](https://github.com/vrm-c/vrm-specification/tree/94e82dd346fa6cf0337c4421728640e5252dd38e/samples) at revision `94e82dd` supplied two inspectable VRM files.

| Sample and attribution | Triangles and mesh allocation | Material and rig observations |
| --- | --- | --- |
| [Seed-san](https://github.com/vrm-c/vrm-specification/tree/94e82dd346fa6cf0337c4421728640e5252dd38e/samples/Seed-san), VirtualCast, Inc. | 45,058 total. Wear 23,374, head 10,550, primary hair 7,880. | 21 UV primitives, 15 textures, ten MToon materials, three morph-bearing primitives. |
| [VRM1 Constraint Twist Sample](https://github.com/vrm-c/vrm-specification/tree/94e82dd346fa6cf0337c4421728640e5252dd38e/samples/VRM1_Constraint_Twist_Sample), © 2022 pixiv Inc. | 36,470 total. Hair 16,600, body 12,814, face 7,056. | 13 UV primitives, 18 textures and seven morph-bearing primitives. Seven materials use world-space outlines. |

Both READMEs specify the [VRM Public License 1.0](https://vrm.dev/licenses/1.0/). Their embedded metadata permits commercial use and redistribution. Seed-san requires attribution. The research uses the files for structural inspection and an attributed comparison render. The generated character uses its own meshes, textures, rig and shader settings. The pixiv comparison uses the same camera and lighting with height aligned to the four-head model. It retains its native T-pose and design.

The sampled pixiv asset produces clean highlights through strand flow, narrow tips, a coordinated UV field and selective outlines. The older Forge model has plenty of geometry and a readable front, with broad soft highlights on the cheeks and some fragmented paint around intersecting fringe volumes. The source study therefore concentrates on the strand cross-section, UV color placement and shading before geometry density.

[MToon 1.0](https://github.com/vrm-c/vrm-specification/blob/94e82dd346fa6cf0337c4421728640e5252dd38e/specification/VRMC_materials_mtoon-1.0/README.md) specifies that vertex RGB is ignored. The previous vertex color transfer cannot provide the same colors in a conforming MToon material. The current pass bakes colors into periodic ring UVs. A front-facing normal and material-color mask restrict the original color transfer. At the seam the first and last texture columns match. The back blends into the modeled palette. Shade color and outline width are controlled by material, and eye ink keeps its original alpha texture with standard glTF Unlit. The editable Blender file displays the baked atlases using its Principled materials. The VRM export applies MToon in the GLB.

## Modeling choices and alternatives

| Approach | Status and application |
| --- | --- |
| Existing primitives | Retained as the reproducible prior model and for small eyesurface accessories, shoes and finger forms. Higher sampling alone produced a much larger model. |
| Landmark fitting on a reusable parameterization | The lower face uses fixed-topology horizontal loops with separate lateral and depth parameters. Connected skin-color spans in the source nudge the visible cheek and jaw loops. A small gap tolerance spans local line art. Narrow bounds around the template reject uncertain slices. Eye surfaces and expressions use the updated depth function. |
| Spline and cross-section modeling | Hair uses the existing strand trajectories with an asymmetric lens section. Each sweep keeps width and depth independent, gives the underside less bulk, and tapers along the controls. This changes cross-section shape even at the same density. |
| Multi-view silhouette constraints | The optional side silhouette adjusts the posterior hair cap after height and landmark alignment. Facial depth, rear strand placement and view texture fusion still need real side and rear evidence. |
| Template/semantic mesh reconstruction | Retain for the next diversity milestone. The current adapted face and hair kernels are reusable, with body, garment controls and initial strand guides still fixture-specific. |

One preliminary cheek fit selected disconnected, similarly colored hair and exaggerated the lower width. The retained fit scans outward from the face center, stops at longer runs of non-skin color and skips rows without sufficient local evidence. This has a synthetic regression test. Input images and point guides remain immutable.

## Optional view input

`--views path/to/views.json` accepts `front`, `side`, `rear`, `parts` and `bones`. Include only available views. Each entry has an `image` path relative to the manifest and a `landmarks` map of image-pixel points, including `crown` and `floor`. Optional common `chin`, `shoulder` and `hip` points allow pose mismatch detection. Use a transparent PNG and the same front art as the normal exporter. The side entry also needs `facing` (`left` or `right`) and `depth_axis_x` in side-image pixels. The test suite covers vertical rescale, translation, posterior-only adjustment and rejection of a mismatched chin.

| Ablation | Evidence in this pass |
| --- | --- |
| A / front only | Four matched-density renders and one voiced export, with the existing numeric rig guide. |
| B / front + side | Synthetic alignment and posterior depth adjustment verified. Real same-character side art is pending. |
| C / front + side + rear | Alignment input supported. Real visual ablation pending. |
| D / C + part map | Alignment input supported. Map-driven segmentation and visual ablation pending. |
| E / D + bone map | Alignment input supported. Current rig uses the existing transcribed joint guide. Automated map decoding and isolated impact are pending. |

## Reproduce the benchmark

The standard CPU tools from [the stylized VRM setup](stylized-vrm.md#reproduce) suffice. Copy the pixiv sample from the pinned link into `output/anime-study-reference/stylized-avatar.vrm` with `stylized-export.json` containing `{"reference_only":true}`. Copy the previous export files at revision `ce9b62f` into `output/anime-study-baseline`.

```bash
node scripts/paper_viewer/verify.mjs output/anime-study-reference --stylized --stills
node scripts/paper_viewer/verify.mjs output/anime-study-baseline --stylized --stills
for n in 10000 30000 66000 156000; do
  bash scripts/run_stylized_vrm.sh "$addon" "output/anime-${n}-toon" \
    --budget "$n" --lens-locks --uv-atlas --style mtoon --stills
done
bash scripts/run_stylized_vrm.sh "$addon" output/anime-66000-unlit \
  --budget 66000 --lens-locks --uv-atlas --style unlit --stills
bash scripts/run_stylized_vrm.sh "$addon" output/anime-30000-elliptic \
  --budget 30000 --uv-atlas --style mtoon --stills
bash scripts/run_stylized_vrm.sh "$addon" output/anime-study-verified \
  --budget 30000 --lens-locks --uv-atlas --style mtoon --fit-front-face \
  --previous-front output/stylized-original-fit/front.png --voice output/narrated-suite-voice
/usr/bin/python3 scripts/stylized_benchmark.py output/anime-study-comparison output/anime-study-verified \
  examples/fixtures/blonde-red-eyes/blonde-red-eyes-4heads.png \
  --before-video output/stylized-original-fit/stylized-motion.mp4
```

### Density observations

A common geometry design, UV algorithm, 256 px atlas size per painted surface, camera, lighting and MToon style were used. Model-specific atlas pixels are resampled from the same source as density varies. The nominal budgets set the sampling bands. Fixed expression patches and discrete control spans keep the result above several nominal counts.

| Nominal band | Actual triangles | VRM bytes | Front IoU to the dense run | Face at 45° RGB MAE to the dense run |
| ---: | ---: | ---: | ---: | ---: |
| 10,000 | 15,978 | 1,067,520 | .9897 | 1.787 |
| 30,000 | 39,594 | 1,714,292 | .9940 | .609 |
| 66,000 | 73,340 | 2,615,576 | .9979 | .311 |
| 156,000 | 156,148 | 4,818,248 | 1.0000 | 0 |

The 15.9k version retains the character and visible motion controls, with visible edges at the cheeks and the hair perimeter. The 39.6k version keeps the hairstyle and eye shape in the front and 45° images at this camera distance. The 73.3k and 156.1k versions reduce small edge variations. Keep the 39.6k range for the next test. The fitted release uses the same sampling band as the 39.6k controlled candidate, with separate front cheek adaptation.

### Visual review axes

Apply the requested 100-point rubric independently from the technical gates. These visual observations are partial. A commercial-quality aggregate needs review by people comparing against a more directly comparable chibi VTuber reference set.

| Axis | Weight | Current observation |
| --- | ---: | --- |
| Character identity | 20 | Original eye ink, palette, proportions and cowlick are recognizable. The aligned front stays close to the previous silhouette. |
| Face | 20 | MToon reduces glossy cheeks and deep soft shadows. The geometry still needs dedicated orbital loops and direct profile evidence. |
| Hair | 15 | The front shows finer tapered shapes. The rear falls into broad tonal regions beside the layered tips and UV detail of the pixiv reference. |
| Anime materials | 10 | MToon introduces readable shadows and outlines. The Unlit comparison isolates the effect of lighting on the unchanged shape. |
| Clothes, body, shoes | 10 | The shirt, shorts trim and clogs remain identifiable. Source cloth shading remains concentrated on the front and motion contact remains unmeasured. |
| View consistency | 10 | Rendered from all five angles with the comparison camera. Accuracy against original side and rear art remains unmeasured. |
| Motion and expression | 10 | Inspect the verified pose, blink, finger, turn and speech captures. The separate body review shows an in-place step cycle and wrist wave. Floor-contact and translation testing remain open. |
| Polygon efficiency | 5 | The 39.6k candidate retains the main forms about as well as the 156.1k control at the tested framing. |


### Retained candidate and next checks

The 39,594-triangle fitted model keeps approximately 25% of the previous 156,148 triangles. Its front RGB MAE is 7.22 versus 7.90 for the prior PBR model. Their front IoUs are .8652 and .8681, respectively. The fit shrinks three lower-face loops, and the ground-truth side profile remains unavailable. The same-density elliptical control shows that the lens section changes the layering around the temples and nape. The larger visual shift comes from replacing broad PBR highlights with MToon and moving the paint into UVs.

Separate technical gates include glTF Validator, the published VRM and MToon schemas, independent Three.js/three-vrm loading, probe movement and reset, five visemes, blink, and decoded videos. The first toon export inherited a specular extension on the unlit eye materials from Blender. The final export removes that incompatible combination and passes the glTF validator with zero errors and warnings.

For the optional body clip, copy each checkpoint's `stylized-avatar.vrm` and `stylized-export.json` into an empty capture directory and run `node scripts/paper_viewer/verify.mjs CAPTURE_DIRECTORY --stylized --body-study`. The two 36-frame chapters share one angle and pose program for each movement. Use `stylized_review.make_video` to encode the capture, and stack before and after at equal size. The movement is in place.

The follow-up needs matching side and rear illustrations and a second, visually distinct stylized character. Reuse the same camera files for the C–E ablations, record adaptation minutes rather than guessing, and keep separate appearance ratings before assigning a weighted total. Prioritize rear hair strand flow and eye-socket/topology design before further density changes.

## Orbital relief and rear strand flow

The next four-head pass keeps the previous MToon palette and motion rig as its control. The existing eye aperture annotations provide the position and size of the orbital field. Local loops follow those guides across the head surface. A bounded depth field recesses the aperture and adds a shallow brow and lower cheek rim. The open-eye surfaces and blink targets use the same depth function. The closed eye and the source iris art remain separate expression layers.

The rear hair uses one continuous cap where the previous model had overlapping large rear lobes. A smoothly fanning groove field shapes the back from crown to nape. The groove depth fades into the crown and sides, and the tips subtly stagger along the nape. A low-contrast line shares the groove in the UV atlas. The rear uses inferred form while the front still uses the annotated source. The upper eye rim and nape retain their deliberately limited relief.

The same camera renders the open, 45°, near-profile and 45° blinking eyes, plus the rear and rear-quarter hair. The revised rear silhouette matches 0.998 of the previous rear close-up by IoU. This measures stability against the earlier inference. Direct likeness needs side and rear drawings. The silhouette budget rose from 39,594 to 45,966 triangles, concentrated in the orbital loops and the grooved cap.

```bash
addon=output/paper-addons/VRM_Addon_for_Blender-4_10_5.zip
mkdir output/anime-flow-before
cp output/anime-study-verified/{stylized-avatar.vrm,stylized-export.json} output/anime-flow-before/
node scripts/paper_viewer/verify.mjs output/anime-flow-before --stylized --stills
bash scripts/run_stylized_vrm.sh "$addon" output/anime-face-flow \
  --budget 30000 --lens-locks --uv-atlas --style mtoon --fit-front-face \
  --facial-flow-detail --previous-front output/anime-study-verified/front.png \
  --voice output/narrated-suite-voice
PYTHONPATH=scripts /usr/bin/python3 - <<'PY_COMPARE'
from pathlib import Path
from stylized_review import compare_face_flow
from stylized_benchmark import video
out = Path("output/anime-face-flow")
compare_face_flow(Path("output/anime-flow-before"), out)
video(Path("output/anime-study-verified/stylized-motion.mp4"),
      out/"stylized-motion.mp4", out/"before-after-portrait.mp4")
PY_COMPARE
```

Next, fit the profile and hair silhouette when consistent reference views are available. Check the new orbital and cap kernels on a second hairstyle and face shape before generalizing the preset. Dedicated eyelid topology, gaze deformation and strand secondary motion remain open.

The frontal source IoU was .8650 compared with .8652 before the pass. The voiced run decoded 328 frames and the 150 full-body frames cleared the clipping check. The before/after MP4 decoded at 1080 × 1920, 30 fps with AAC. Khronos glTF Validator reported zero errors and warnings. The VRM and MToon extension schema checks and 17 unit tests passed.
