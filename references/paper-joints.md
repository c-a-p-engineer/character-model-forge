# Continuous Paper VRM joints

The exporter takes the same guided PNG rig used by the 2D backend. The guide supplies the head, garment, limb and face masks and the anatomical pivots. The generator works in source pixels and uses local dimensions to adapt to body proportions. Selecting this backend requires an annotated front view and visible parts. The exporter preserves the original PNG and writes textures and inferred regions into the generated model.

## Topology and skinning

- Each upper limb, forearm and hand share one textured mesh. Each thigh, shin and foot share another. The geometry follows the occupied alpha spans along the limb. Long intervals cover the rigid sections. Closely spaced rows cross each main hinge and distal joint. Adjacent rows share vertices, so the former cut through the source outline has a shared position, UV and skin vector on both sides.
- The head and torso share a surface. Narrow grid intervals near the neck, sleeve and hip carry transitions to the head, upper-arm and upper-leg bones. The face detail remains attached to the head. An independently skinned hair tuft follows a path estimated from the tuft mask.
- Distances from the joint, local silhouette width and distance between joints define the transition bands. Smoothstep curves distribute the limb vertex weights over up to three adjacent bones, and the torso distributes weight over at most four bones. All weights use the standard VRM/glTF skin attributes. No corrective shapes, bone-angle callbacks or external inference are required for deformation.
- The generator extends the color under the shoulder and hip garment joins using samples and dimensions from the PNG rig's underpaint. It clips that small extension against source alpha and composites visible artwork over it. The hidden fill has no added ink. Depth offsets separate the garment surface from the four limb surfaces. This strategy preserves existing source ink at former skin cuts. It does not reconstruct an occluded rear view or paint a new silhouette outside the source support.
- The skill uses the same CPU-only Blender, VRM Add-on, Pillow, Chromium with SwiftShader, Three.js, three-vrm and FFmpeg setup and licenses as the [original Paper VRM](paper-vrm.md#dependency-and-asset-terms). No new runtime dependency was added.

## Replay

First install the pinned tools and get the verified Add-on ZIP using the [setup commands](paper-vrm.md#reproduce). Pass a fresh output directory each time. The positional voice directory remains available for the separate narrated review.

```bash
addon=output/paper-addons/VRM_Addon_for_Blender-4_10_5.zip
for heads in 2 4 6; do
  bash scripts/run_paper_vrm.sh "$addon" "output/paper-joints-${heads}heads" \
    --rig "examples/fixtures/blonde-red-eyes/rig-${heads}heads.json" --joints
done
bash scripts/run_paper_vrm.sh "$addon" output/paper-joints-baseline --legacy --joints
PYTHONPATH=scripts /usr/bin/python3 - <<'PY'
from pathlib import Path
from paper_joint_review import comparison

before = Path("output/paper-joints-baseline")
after = Path("output/paper-joints-4heads")
comparison(before, after, after / "joint-before-after.png")
PY
```

`--legacy` uses the original four-head mesh, weighting and hair path. Both renderers load an actual VRM through the same independent viewer. The viewer aligns the normalized bind pose to the source directions for measurements. Standard viewers can pose the file using normal humanoid controls. They may open it in the normalized bind pose.

## Reading the report

`joint-motion.mp4` is a 156-frame, 12 fps review with Japanese labels. The suite holds each prescribed elbow angle and includes standing, both arms raised, knee bend, squat, front-view steps, hand waving, neck tilt, jump and one 360° turn. The video has no voice track. `joint-poses.png` presents the key poses. `joint-viewer.json` and `joint-report.json` keep the control checks and pose measurements alongside the retained frames. The comparison command adds a full-body sheet and elbow and neck close-ups.

The report compares neutral silhouette IoU and RGB MAE against the aligned reference. Per-joint disks measure the drop in local alpha coverage and increase in bright uninked boundary pixels from neutral, normalized by disk area or boundary pixels. Record these as cues for visible seams. Normal occlusion can change either value. Alpha masks provide a count of extra detached pixels and flag frames touching the image border. The viewer reports signed face flips, intra-surface boundary intersections in the paper plane, projected edge-length ratios at the 5th and 95th percentiles, maximum adjacent weight difference and normalization error. The sampled boundary crossings do not represent an exact global intersection test. Transparent faces and face morph overlays are excluded from geometry diagnostics. No absolute score is assigned to an inferred side or back view.

The generator's acceptance gates cover neutral art, normalized weights, loaded expression and bone movement, pose reset, and complete video decode. Inspect the motion sheet, video and joint close-ups together when choosing a backend or changing a weighting curve. The measurements are sensitive to mesh density, so compare the type and position of a visible defect alongside raw face counts.

## Verified results

The 2-, 4- and 6-head fixtures each produced a VRM and a fully decoded 156-frame video in the Chromium SwiftShader viewer. The independent loader exercised the humanoid, sleeve, hair and eight expression controls. All three glTF JSON chunks and VRMC_vrm extensions validated against [glTF revision da88a3b](https://github.com/KhronosGroup/glTF/tree/da88a3bbbe168cc728eddf71fa5e1915cc2c0629/specification/2.0/schema) and [VRM revision 94e82dd](https://github.com/vrm-c/vrm-specification/tree/94e82dd346fa6cf0337c4421728640e5252dd38e/specification/VRMC_vrm-1.0/schema).

| Fixture | Reference silhouette IoU | RGB MAE (0–255) | VRM bytes | Triangles in GLB | Clipped frames |
| --- | ---: | ---: | ---: | ---: | ---: |
| Legacy 4-head | 0.9958 | 1.569 | 1,809,520 | — | — |
| 2-head | 0.9973 | 1.505 | 880,560 | 1,936 | 0 / 156 |
| 4-head | 0.9961 | 1.647 | 876,644 | 2,464 | 0 / 156 |
| 6-head | 0.9944 | 1.391 | 712,640 | 1,832 | 0 / 156 |

On the four-head fixture, the baseline, initial continuous version, and widened-hinge version had maximum disk coverage losses of 11.4%, 1.6% and 1.9% in the 90° test. The final angle passes showed 0.9% at 45° and 2.5% in the wave compared with 5.0% and 6.6% in the baseline. The 90° crop shows a continuous exterior contour where the hard cut produced a corner and an interior interruption. The final 135° crop still compresses the inside of the bend. Its coverage loss rose from 17.7% in the baseline to 23.0%. Increasing the available transition width reduced the detected 135° inverted triangle count from five to four relative to the initial continuous version. The four-head VRM shrank by 51.6% from the legacy output.

The raised-shoulder test still detects projected folds (29 triangles and 7 intra-surface boundary crossings on the four-head build), particularly near the cuff and garment blends. The two-head build has tighter overlaps against the hair, and the six-head build reaches 47.6% maximum local coverage loss at 135°. These stress poses remain open. The stance, motion suite and close-ups document the observed performance. The guides come from the same hair and garment family, so outfit generalization remains untested.

Next, isolate the raised shoulder and deep-elbow folds with per-joint silhouette masks and compare a shoulder-specific weight region with pose-space corrective prototypes. Keep corrective experiments separate from standard skinning unless they yield a reproducible visible benefit. Develop profile/back texture reconstruction separately from the frontal line work. The 360° test currently shows a thin edge-on silhouette and the reverse of the front art.
