# Four-head first mission validation

Validated on 2026-11-28 from base `3b0ef65f429c3bed1ef780cf7d03654a7571aeb7` on Codex Cloud. The source is the [owner-provided four-head fixture](../examples/fixtures/blonde-red-eyes/README.md), Git blob `b47ded7fc6f039f641012353fa10bef7a5c0b51a`. The first mission preserved the source bytes and scoped the tests to this one illustration.

## Selection

The frontal PNG has distinct eye, hair, clothing, arm and leg shapes. A guided layered PNG rig keeps visible artwork in the extracted textures and can be evaluated without GPU or GUI. SVG tracing and stylized 3D can change the brush lines, gradients or proportions. Live2D-style meshes, layered 2.5D and Paper VRM require more deformation, hidden-surface or export work. Those formats were considered during selection. The motion target for this milestone is the editable planar model's tested angular range.

## Evidence

| Check | Observed |
| --- | --- |
| Static match | Silhouette IoU 1.000, RGB mean absolute difference 0.000/255 against a common light background, changed alpha pixels 0. |
| Model | 14 independent hierarchy nodes and separate editable PNG tiles. Blink and mouth overlays and 13 inferred joint caps have recorded provenance. Both candidates passed the version 1 JSON Schema check. The selected rig reloads from its portable ZIP. |
| Key motion | Neutral, head tilt, arm raise with elbow and wrist rotation, step with knee and ankle rotation, blink and mouth state. No canvas clipping in the tested motions. Independent transform tests also exercised controls outside mirrored demo poses. |
| Interpolated motion | All 80 frames passed the joint probes with 0% missing samples. Maximum 3 additional pixels outside the largest connected component at quarter resolution. |
| Encoded demo | 480 × 720 H.264, 16 fps, 80 frames, 5 seconds. All frames decoded. The peak pose in each segment was inspected from the encoded clip. |
| Structured tests | Four `unittest` tests exercised pivot inheritance, detached alpha detection, asset path confinement, fixture immutability, neutral rendering and independent movement. |
| Resources | Linux x86-64, CPU only, quota 2 cores and memory limit 8 GiB. On the reference run, 11.03 s elapsed, 95,428 KiB peak Python RSS and 147,560 KiB peak child RSS. Both peaks are process-level observations. Dependencies are listed in the [audit](dependencies.md). |

## Iteration and failure analysis

| Checkpoint | Observation | Change |
| --- | --- | --- |
| Initial cutout | Neutral matched. Wave dragged shirt and shorts slivers with the arm. 73 joint samples were lost across key poses. | Kept the neutral partition and measured articulated seams separately. |
| Initial bridged | Joint loss fell to 0, but the wave still had 429 extra detached quarter-scale pixels. | Rerouted limb ownership through the transparent gap. Moved the ankle cut above the shoes and drew antialiased joint caps behind visible pieces. |
| Limb-refined | Wave fragments fell to 1 additional quarter-scale pixel. The new connected-component gate rejected the model because head tilt had 70 additional pixels near the shoulder. | Located the offending component and traced the hair/shoulder boundary so the shirt stayed on the torso. |
| Accepted | On the final guides, cutouts lost 62 joint samples. The bridged candidate lost 0, preserved the static match, and kept detached-area change at 3 pixels or less in key poses and all motion frames. | Stopped after visual and technical review. |

The discarded candidates contain original evidence of errors. Connected pixels incorrectly assigned to the moving part can evade the component check, so pose inspection stays an acceptance gate. Facial patches are reviewable at close range and should be kept separate from visible source art.

## ROADMAP rubric

| Criterion | Score | Evidence and limits |
| --- | ---: | --- |
| Identity | 24/25 | Blonde hair, red eyes, outfit and face remain recognizable throughout the motion demo. |
| Face and hair | 17/20 | Original inks and color in neutral. Closed-eye patch is simplified at the fringe, hair moves with the head and mouth uses one inferred open shape. |
| Clothing | 14/15 | Shirt and shorts now stay on the torso. Some bent arm and ankle contours still show the cutout joins. |
| Silhouette and proportions | 14/15 | Exact neutral metrics. Mild contour notches are visible during some bends. |
| Motion and deformation | 12/15 | Verified independent articulated motions and facial states within the tested planar range. Foreshortening and natural weight transfer are outside this rig's motion model. |
| Technical validity | 10/10 | Editable assets reload, schemas validate, source hash matches, renders and MP4 were checked. |
| Total | 91/100 | Visual scores are qualitative. The tested hard gates passed. |

Unassessed for this planar format are 3D depth, rear and side geometry, and VRM viewer interoperability. Independent hair controls and audio-driven lip sync were outside the verified scope. The next useful development target is reducing elbow and ankle contour notches with a small image-space deformation or improved local seam treatment, while retaining the accepted rig as a regression reference.

## Output

The Cloud validation run is under `output/four-heads/`. The editable bundle is `model.zip`, original/neutral/wave sheet is `comparison.png`, and the encoded-film sample sheet is `decoded-motion.png`. See `bridged/motion.mp4` and the machine-readable `report.json`. Earlier Cloud checkpoints are preserved under `output/first/`, `output/refined/`, and `output/verified/`. Generated assets and renders stay in the Cloud output directory. Reproduction commands are in the [README](../README.md).
