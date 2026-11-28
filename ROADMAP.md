# Development Roadmap

The four-head fixture now has verified v0.1 foundations and the first usable guided PNG rig. See the [four-head validation record](references/four-head-qa.md). Version numbers remain targets.

## Principles

- Single reference image as the minimum input; optional additional views improve reconstruction.
- CPU-only and headless execution as the baseline; Codex Cloud compatibility must be demonstrated, not assumed.
- Preserve original pixels where possible. Distinguish visible evidence from inferred or reconstructed parts.
- Start with a working 2D pipeline before extending to 2.5D and full 3D.
- Reuse established tools; keep the agent workflow independent of any one modeling backend.
- No mandatory paid service or GPU. Do not add fragile dependencies merely for convenience.

## v0.1 — Foundations and static baseline

- [x] Create an installable agent skill (SKILL.md), references, scripts, schemas, examples and tests.
- [x] Define the reference-image manifest, coordinate conventions, character parts, landmarks, hierarchy, and provenance.
- [x] Implement CPU-only image loading, alpha-mask generation, cropping and compositing.
- [x] Add a reproducible command-line runner, deterministic rendering and environment checks.
- [x] Establish a synthetic or explicitly redistributable test fixture.

Acceptance: from a fixture, produce a transparent billboard model, reconstructed reference-pose image, manifest and run report using documented headless commands. Record runtime, peak memory where available, and dependencies.

## v0.2 — Paper rig (first usable model)

- [ ] Extract head, hair, torso, limbs and face parts using guided masks and image processing.
- [ ] Support layered PNGs, pivots, bone hierarchy, z-order, and simple forward/inverse kinematics.
- [x] Reconstruct missing overlap regions where necessary; flag uncertain content.
- [x] Implement blinking, mouth states, head tilt, arm gestures and simple leg motions.
- [x] Generate a preview/contact sheet and a short motion demo.

Acceptance: neutral composite matches the reference within documented tolerances; prescribed motion tests produce no unacceptable gaps, clipping or disconnected joints. Save editable parts and rig data.

In the verified fixture, hair is part of the head group, and the body rig uses forward kinematics. Independent hair and inverse kinematics remain open.

## v0.3 — Evaluation and iterative refinement

- [ ] Measure aligned silhouette IoU, masked image similarity and region-level differences.
- [x] Add visual review for character identity, face, hair, costume, proportions and motion.
- [ ] Detect invalid assets, bad transforms, joint gaps, clipping and unstable deformation.
- [ ] Implement a bounded render → evaluate → patch → rerender loop.
- [x] Retain candidate versions, scores, failure reasons and the best valid checkpoint.
- [ ] Build regression cases covering varied poses, hairstyles and clothing.

Acceptance: demonstrate a measurable improvement over an initial candidate while passing technical and motion gates. Stop at target quality, budget limit, plateau or repeated regression; return the best verified result even when the target is unmet. Do not optimize solely for a static image score.

The first mission checks whole-image similarity, joint coverage, stray components and clipping. The subsequent proportions check exercises the same motion suite on two-, four-, and six-head fixtures with separate guides. Region-level metrics and additional hairstyles and clothing remain open.

The current 2D pipeline is saved as a [reproducible baseline](references/baseline.md). Wrist deformation and other 2D improvements are recorded in the [deferred backlog](references/next-milestone.md#deferred-2d-improvements).

## v0.4 — Paper VRM

The first four-head prototype was exported and verified in an independent viewer. See the [measured results and replay steps](references/paper-vrm.md) and [acceptance scope](references/next-milestone.md#first-deliverable-and-acceptance).

- [x] Generate flat textured meshes with a VRM-compatible humanoid skeleton using headless Blender or another suitable backend.
- [x] Export VRM 1.0 with valid materials, metadata and rig.
- [x] Implement blink, smile, surprise and five vowel expressions in the four-head Paper VRM prototype.
- [x] Validate loading, required humanoid bones, skinning and representative motion in a VRM viewer.
- [x] Test face-on and oblique views, explicitly documenting limitations of flat geometry.

The [continuous joint backend](references/paper-joints.md) adds source-guided topology, shared limb textures and an independent 12-case motion review for guided proportions.

- [x] Share vertices, UVs and blended weights across elbows, wrists, knees and ankles. Blend the neck, garment and hip transitions.
- [x] Compare deformation in 2-, 4- and 6-head builds with the four-head legacy baseline.
- [ ] Reduce inside folds at extreme elbow flexion and raised shoulders. Prototype pose-space correctives separately if standard skinning reaches its limit.
- [ ] Evaluate different outfits and asymmetric poses, and improve pixel-level detection of missing ink and tissue-specific volume loss.
- [ ] Evaluate limited profile and rear art independently of the frontal joint work.

Acceptance: a valid VRM file loads in a reference viewer and performs representative motions; preserve the reference-pose appearance. Paper VRM is a project-specific model style, not a new VRM standard.

## v0.5 — Deformable 2D

- [ ] Generate triangulated meshes, weights, deformation controls and facial parameters.
- [ ] Support eye motion, blink, lip sync, hair sway and limited head turns.
- [ ] Explore SVG and PixiJS backends; assess interchange with open puppet formats.
- [ ] Add mesh quality, deformation and expression regression tests.

Acceptance: smooth animated expressions and poses without severe triangle inversion or texture stretching. Keep a compatible static reference-pose render.

## v0.6 — Layered 2.5D and multi-view

- [ ] Add layered depth, parallax and shallow relief meshes.
- [ ] Explore front, oblique, side and back sprites when additional views exist.
- [ ] Reuse 2D parts and rig data where possible.
- [ ] Test view transitions and occlusion handling.

Acceptance: consistent appearance across documented supported view ranges; inferred views are identified as such. Do not promise accurate hidden geometry from a single image.

## v0.7 — Procedural stylized 3D

- [ ] Generate reusable stylized body, face, hair and clothing meshes.
- [ ] Add parametric proportions, toon materials, UVs, rigging and expression morphs.
- [ ] Produce comparable reference-pose renders and motion samples.
- [ ] Validate VRM export and improve shape using multi-angle feedback.

Acceptance: a complete volumetric rigged model with usable appearance and deformation; compare against the 2D and paper VRM baseline. Document reconstruction uncertainty.

## v1.0 — Multi-backend Character Model Forge

- [ ] Unified agent entry point and backend selection based on environment, intended motion and fidelity.
- [ ] Stable data schema and extensible generation/export adapters.
- [ ] Reproducible build manifests, dependency and asset license inventory.
- [ ] Documented install, examples, compatibility matrix and recovery procedures.
- [ ] Verified CPU-only headless workflow, including actual Codex Cloud tests.
- [ ] Regression benchmark for fidelity, motion, runtime and resource consumption.

Acceptance: a user can supply an image, select a supported model type, and obtain an editable, validated output with a QA report and reproducible instructions. Full-detail 3D remains a research track until evidence supports its inclusion.

## Evaluation policy

Initial proposed rubric (100 points, calibrate against test fixtures): identity 25, face/hair 20, clothing 15, silhouette/proportions 15, motion/deformation 15, technical validity 10. Score only observable criteria; mark missing or unsupported criteria separately. Static similarity metrics are evidence, not a substitute for visual or motion review. Invalid exports and severe deformation failures are hard gates regardless of score.

## Dependency sustainability

Prefer maintained, documented projects with stable formats and clear licenses. Evaluate release history, maintainers, issue activity, usage, forks, and replacement cost; stars alone are not sufficient. Pin tested versions, record sources and license notices, and maintain recovery instructions or authorized mirrors where appropriate. No GPU model weights, third-party assets or code may be redistributed without verified rights.

## Backlog / research

Optional CPU segmentation and inpainting models; multi-image reconstruction; interchangeable animation clips; Remotion integration; open 2D puppet export; full-detail anime 3D. Promote only after measurable benefit and feasibility testing.
