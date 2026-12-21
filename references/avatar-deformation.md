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

## Human gait review

Apply this to human or anime-style full-body locomotion, not to every VRM. Use the existing Forge walk/run generator for baseline clips. Treat foot contacts and body proportions as design inputs; don't copy joint angles from one body onto every rig.

1. **Mark the support first.** On a side view, label left and right contact, weight transfer, and swing. A normal walk keeps at least one foot on the ground and includes brief two-foot support; the jog sample uses alternating supports and a flight phase. Don't force flight into every running style. Decide whether the result is in place or travels before judging slide.
2. **Match this avatar.** Mark the hip joint under the pelvis, the knee bending direction, ankle, heel, ball of the foot and toe. Use the target's actual leg lengths and shoe sole. Adjust ground height and stance anchors, then solve the knee and ankle for the target instead of copying source rotations alone. Where the rig has no toe bone, judge the sole in the render and report the approximation.
3. **Make the torso follow the support.** Shift the pelvis toward the supporting leg and coordinate pelvis and chest rotation with the opposite arm swing. Layer the spine response rather than rotating the whole upper body as a block. Check the silhouette at peak reach; adapt the amount to character style, not to fixed anatomical angles.
4. **Review the delivered animation.** Use the same frame times, lighting and framing for front and profile reviews. Inspect heel/forefoot contacts as appropriate for the gait, sole height, planted-foot world-space drift (or treadmill-speed-compensated drift), knee direction and abrupt flips, waist/clothing overlap, and the loop seam. If transitioning between gaits, preview walk → jog → walk and look for contact pops, foot drag and sudden pelvis jumps. Set tolerances for the target size and footage, log measured values and inspect the actual mesh, not only the source skeleton.
5. **Record the result.** Keep the old clip and return the candidate, foot-contact landmarks or frame numbers, the before/after renders, and unverified conditions. No walk-to-run transition generator is added by this guide; author or blend the transition in the target animation system and verify it there if requested.

### Optional comparison source

[Original post by なべ](https://x.com/nabe_ai_dev_pt/status/2134499594671366246) · [Gait Motion 0.1.0, pinned source and license](https://github.com/na-bey/gait-motion/tree/2612fc64a7327f8a0c5cfdbe87585b9b916298c5). The author's Python example emits walk, jog and mixed BVH clips plus CSV from a synthetic skeleton. It is a comparison reference, not a Forge dependency or a drop-in VRMA. Check axes, scale, rest pose and bone mapping before importing or retargeting. The upstream license covers the sample code and packaged documentation, not the article, example media or third-party characters. No upstream code or assets are bundled here. Joint positions and contacts are animation diagnostics, not measured forces or clinical findings. The new review has not yet been applied in a same-avatar before/after render.
