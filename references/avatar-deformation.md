# Deformation and shared motion review

The Paper VRM [motion suite](motion-suite.md) exercises the existing 2.5D backend. For a volumetric VRM 1.0, the following optional CPU utilities came from separate avatar production experiments. Python with NumPy 2.3.5 supports the seam helper; the gait tool also uses SciPy 1.17.0. Install these only when using these utilities. The baseline portrait and Paper workflows retain their Pillow dependency.

## Check separately mapped boundaries

Import `boundary_cycles(points, triangles)` and `align_cycle(moving, fixed)` from [paired_seam.py](../scripts/paired_seam.py). Work in a common **rest-space coordinate system**. The first function rounds coordinates to the requested decimal precision on a diagnostic copy, joins coincident positions for edge counting, and returns unique positions, an inverse vertex map and unbranched boundary cycles. Select the intended rings manually on each mesh. For equal sample counts, the second function finds the lowest squared-error cyclic correspondence, checking both orientations. Check distance, visually confirm the pairing and apply any edit to all original UV-split copies. Preserve UVs, normals and materials separately. The utilities return correspondences; they do not weld, fit unequal rings or transfer skin weights. Recheck the seam under head turn, raised shoulders, shading and inverted outlines.

## Generate a shared walk or run

```sh
python scripts/vrma_gait.py private/avatar.vrm walk private/walk.vrma
python scripts/vrma_gait.py private/avatar.vrm run private/run.vrma
```

The CLI reads the source's rest joint positions and emits original periodic in-place humanoid animation with two-bone foot IK, opposing arm swing and pelvis motion. It expects a conventional upright T-pose, nondegenerate limb lengths, metres, Y up and +Z forward. Optional chest/neck/shoulder positions can be interpolated. The emitted skeleton is reconstructed from positions; it does not copy source joint rolls, textures, model meshes or identifiers. The motion still encodes proportions, so treat clips from a private source as private production outputs.

Use the **same clip bytes and timestamps** when testing different models. Compare old model / old clip, old model / new clip, new model / old clip and new model / new clip. Check planted feet after adding the recorded treadmill speed; an in-place clip intentionally travels back relative to the hips during stance. In tests, serialized joint rotations are composed back to ankle positions at sampled stance times. This tests the generated source skeleton. Retargeting to shorter legs, shoes, runtime IK and interpolated contacts can still introduce drift.

For an elbow pinch or a small dark spot near a shoulder, first hold pose, light, camera and background fixed. Toggle possible inner garments, outlines, Unlit and Clay. Inspect at rest and at peak flexion. Record the visible primitive and whether the issue follows pose, texture or view. Check sleeves and shoe contact in the decoded final output. A small number of depth samples, finite spring rotations or a passing validator cannot establish collision-free motion throughout a clip. Inspect the transition between dissimilar clips as well as isolated poses.

## Short limbs and enclosed body props

- For squat mascots, inspect the **lowest point of the posed foot mesh**, not just the ankle or an IK target. The support ankle can stay still while a shin-weighted ring drags the sole below the ground. Keep the contact region with the foot and soften the weight transition higher up; recheck the silhouette at deep flexion. Measure world-space support drift and ground clearance on the exported preview timeline, including between frames. Compare walk with continuous support to run with a brief unsupported phase, and check take-off and landing for the jump.
- For a lantern or other clear body prop, model an inset transparent shell with its edges captured by frame or gasket geometry. Leave the surrounding cage, glazing and light anchored to the same rigid parent. Sample the moving arms and tail against the prop and report designed frame/gasket engagement separately from uncontrolled intersections. If using a thick shell with alpha blending, review the actual target viewer with front, side and rear views: multiple surfaces can compound opacity, and back-face sorting may differ. Verify the emission switch on the reopened model; Blender lighting or a Blender animation does not imply a real light or action in the VRM. This is appearance and fit QA, not physical safety certification.
