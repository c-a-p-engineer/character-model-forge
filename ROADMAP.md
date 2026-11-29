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

### Keshin2D backend

- [x] Verify the official viewer and a bundled model on headless CPU WebGL2.
- [x] Generate a guided waist-up native model, stills, and a deterministic demonstration with local VOICEVOX timing.
- [ ] Test reuse with another character and the original full-resolution transparent drawing.
- [ ] Validate occluded-region paint, eye expression sheets and a larger pose range.
- [ ] Add articulated full-body parts and integrate the recorded timeline with the video studio.

[Reproduction, licenses, and motion review](references/keshin2d.md)

### Source-preserving full-body 2D

- [x] Verify lossless visible-pixel ownership, PNG layering, PSD interchange, and a CPU image2live2d mesh rig on a repository fixture.
- [x] Render a transparent headless viewport, score the neutral pose separately, and verify a 30-second voiced demo.
- [ ] Register the requested original file and validate genuine See-through PSDs.
- [ ] Improve sleeve and hair underpaint, hand controls, and planted-foot motion. Verify a different character design and an independent INP runtime.

[Full-body trial and replay](references/fullbody-2d.md)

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

### Paper VRM backlog — Shoulder and sleeve deformation

Start with the four-head fixture. When both arms are raised, the viewer reports 29 projected triangle flips and seven intra-surface boundary crossings. The rendered fold near the sleeve and underarm is visible, and the existing 12-case suite can reproduce it. When this track resumes, stabilize this joint before tuning the elbow at 135° or adding new views. [Baseline renders and replay](references/paper-joints.md#verified-results)

1. Render the neutral, single-arm lift and both-arms-up poses at matching zoom and angles. Follow each cuff and the underarm from rest to maximum lift. Record shoulder-local flips, crossings, coverage loss and visible line breaks. Keep the whole-pose counts for comparison with the saved baseline.
2. Test an anatomically localized shoulder weight field and joint-loop layout derived from the guide and garment mask. Check that the cuff follows the upper arm, the chest stays stable and the inner sleeve retains coverage. Use standard VRM skinning for the first comparison.
3. Compare each candidate with the current four-head VRM. Require a visibly smoother sleeve contour and fewer shoulder-local flips and crossings. Preserve the neutral-art gates, the 90° elbow and hand-wave results, and independent sleeve and expression controls. Rerun all 12 poses on all three proportions before adopting an improvement.
4. Save the same-angle before/after close-ups, motion video, pose reports and reproduction command. If standard weights reach a plateau, record where and test pose-space correction as a separate candidate with its viewer requirements.

After the shoulder pass, address inside-elbow folding at 135°. The current maximum local coverage loss is 23.0% on four heads and 47.6% on six heads. Keep the [deferred 2D items](references/next-milestone.md#deferred-2d-improvements) and profile/rear artwork on their existing tracks.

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

<a id="next-model--four-head-stylized-3d-vrm"></a>

### Four-head stylized 3D VRM

The first fixture-specific model has passed export, multi-view rendering, shoulder, elbow, knee, head-turn and blink checks. See the [results and replay](references/stylized-vrm.md). Generalizing the generator to other character designs remains open.

The initial scope was to build one volumetric model from the existing four-head front illustration and its annotated proportions. The first 3D pass tests whether the character reads consistently from the side and back and whether the arms, legs and head deform in depth. Volumetric geometry supports these tests directly. Layered 2.5D remains a separate option for shots that need strong frontal resemblance over a limited camera range.

1. Use headless Blender Python on CPU to block out the head, hair, torso, sleeves, arms and legs. Preserve the four-head proportions, blonde hair and cowlick, red eyes and main clothing shapes. Record the assumed side and rear shapes.
2. Export a skinned VRM 1.0 and load it in the existing independent viewer. Render front, three-quarter, side and rear comparisons and a 360° turn. Require recognizable character features at the front and coherent hair, clothing and silhouette through the turn.
3. Verify shoulder raise, elbow and knee bend, head turn and blink. Save the VRM, pose sheet, motion clip and replay command. Add speech and detailed cloth or hair deformation in a follow-up pass.
4. Compare the front render with the source and Paper VRM. Use the same pose names where applicable. Report any visible distortion and identify inferred depth features separately from observable source details.

The [front refinement and VOICEVOX review](references/stylized-vrm.md#front-refinement-and-voicevox) adds tapered bangs, revised eye shaping, surface-aligned shirt folds and the five VRM vowel expressions. Next, measure local silhouette fidelity around the bangs and cheeks and compare interpolated vowel transitions with the current phoneme-aligned speech baseline.

The [4-head detail pass](references/stylized-vrm.md#four-head-detail-pass-from-the-front-diagrams) integrates front-view diagram landmarks, finger joints, hollow sleeves and extra rear hair geometry. Side and rear reference fitting, finger contact tests and hair physics remain follow-up work.

The [source likeness pass](references/stylized-vrm.md#source-likeness-and-denser-meshes) refines the cheek and hair geometry, transfers original eye artwork onto curved skinned surfaces and bakes selected source colors into the front-facing mesh. Next, fit the profile, nape and sleeve silhouette against side and rear references when available.

### Anime VRM quality benchmark

The [anime quality study](references/anime-3d-modeling.md) compares official examples, introduces lens-section hair with UV-baked source colors, and tests four tessellation bands in MToon. It retains a roughly 40k-triangle candidate and the prior 156k export. Next, use aligned real side and rear art to fit face and back-hair geometry. Add clothing contact QA, a held-out character, the B–E visual ablation, and a matched commercial chibi benchmark before setting an aggregate quality threshold.

The [orbital and rear strand pass](references/anime-3d-modeling.md#orbital-relief-and-rear-strand-flow) adds aperture-driven orbital loops and a continuous grooved cap. Five-angle and blink renders are available. Profile and nape fitting against original views, dedicated eyelids, and a second character remain follow-up work.

### External head integration

The [head study](references/external-head-study.md) rendered the current head, a fitted CC0 Vivi head, an AniForge procedural control, and a hybrid of the Vivi face and Forge hair with the same CPU cameras. The hybrid preserves 41 donor morphs and visibly blinks and opens its mouth. It uses 26,348 head triangles versus 33,732 for the current head. Native eyelids and mouth topology improve the profile, while the donor eyelid shape and jaw still weaken source likeness. The baseline remains the release VRM. Next, fit original eyelid and chin landmarks and test the scalp and neck junction before re-rigging or exporting. Capture a second character and aligned side/rear art before claiming generality or completing the input ablation. [Sources and licenses](references/external-research.md)

### Multi-view hair checkpoint

The [hair-only study](references/multiview-hair.md) uses the supplied side and rear art to constrain the existing cap and transfer softened pigment to the rear UV atlas. It preserves the baseline face and body payloads. Next, annotate strand ends and test a few thin, independently tapered rear locks before reducing tessellation or running view ablations.

The [rear strand comparison](references/rear-hair-handoff.md) tested three shell-mounted ribbons and a sculpted hem. D3 remains the reference after visible attachment seams and insufficient separation of rear locks. Continue with a shared-boundary or partitioned-surface prototype before optimizing mesh counts.

### Modular Avatar Generation

[Milestone 1](references/modular-avatar-m1.md) compared D3, a minimally edited CC0 VRoid base and a licensed bob swap. Face and hair use human-authored topology. Outfit fidelity, scalp junctions and Spring Bone migration remain open.

[Milestone 2](references/modular-avatar-m2.md) ranked two license-checked hairstyles and built VRM 1.0 from four-head multi-view art and six-head front-only art. The shared wardrobe and silhouette-based appearance estimates remain provisional. Fit rights-cleared garment categories individually before extending the catalog.

[Four-head reference fit](references/four-head-reference-fit.md) preserves D3 face and rig while applying registered garment colors, folds and edging from the reference. The procedural checkpoint can serve the current four-head design while suitable modular garment assets are evaluated.

The [four-head anime head pass](references/four-head-anime-head.md) integrates nose and chin relief into the face, narrows the front lock sections and returns the rear hair hem inward. Compare the side profile and movement to the reference-fit checkpoint before making further changes to the silhouette.

The [NPR material benchmark](references/npr-benchmark.md) compares the unchanged four-head avatar with Vivi, a pixiv VRM 1.0 sample and two SD Unity FBXs. Keep the F material profile as a review candidate. If the remaining broad hair surfaces are unacceptable after review, prioritize the hair topology rather than renderer complexity.

The [anime mesh architecture study](references/anime-mesh-architecture.md) measures the SD Unity Chan and SD Toko references and compares F with two new hair profiles. G is the review candidate for thinner bangs (45,634 triangles). H adds rear panels (35,378 triangles) and exposes root seams and visible gaps. Keep F as the baseline. The next geometry experiment is a small set of rear strands with staggered, integrated roots and a shared nape surface. Test at least one other style before generalizing.

The [neural 3D study](references/neural-3d-generation.md) runs TripoSR on CPU and produces textured-by-vertex GLBs with multi-view stills. Direct use is deferred because the face, hair and clothes form one noisy surface. Preserve the current VRM pipeline, and test isolated shape constraints or a licensed semantic generator before transferring geometry.

The [part-based neural study](references/neural-part-fitting.md) tested masked hair, shirt and shoe assets at 96³ and 128³. TripoSR reproduced front contours and flattened the parts. The bounded rear hair fit preserved the VRM structure and rejected the neural depth prior. Next, keep G for modeling and validate a geometry-gated color projection on existing UVs or test a licensed semantic generator before attempting part swaps.

The [art-first full-body study](references/art-first-avatar.md) preserves the Vivi face and hair and fits Forge wardrobe parts to the edited rig. The 31,239-triangle VRM is available for visual review. Verify waist and shoe contacts, then test a small occlusion-aware color transfer on the existing UVs before expanding the wardrobe.

### Hybrid VRM quality checkpoint

The first multi-input [Hybrid checkpoint](references/hybrid-vrm.md) adds normalized silhouette-derived volume, optional MToon backing and a portrait QA export alongside the original Paper profile. It includes short-hair and hoodie coverage independent of the earlier fixture family. Continue with deep-joint deformation and 3D contact checks, then broaden segmentation and fixture coverage before treating the exports as production-ready. The checkpoint records the remaining face, hair, clothing, rig and motion gates.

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
