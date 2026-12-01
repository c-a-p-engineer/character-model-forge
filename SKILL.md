---
name: character-model-forge
description: Generate and validate an editable character model from a reference illustration. Use for CPU/headless character part extraction, layered PNG rigs, reference comparisons and bounded motion QA.
---

# Character Model Forge

1. Read [ROADMAP.md](ROADMAP.md) for the evaluation rubric. Confirm the asset license and record the source hash. Inspect RGBA, framing, overlap, drawing order and the limits of the intended motion.
2. Choose a backend based on the delivery format and motion. Use layered PNG for frontal animation. For a frontal VRM use [continuous Paper VRM](references/paper-joints.md). For a volumetric VRM follow the [anime 3D workflow](references/anime-3d-modeling.md) and preserve the inspected front, side and rear checkpoints. Use a single neutral billboard when articulation is dispensable.
3. For a new fixture, read [the mask and rig guide](references/rigging.md). Copy [the configuration template](templates/guide-v1.json) next to the input PNG. Annotate ownership boundaries, pivots, source-color samples and representative poses. Put plausible hidden paint and expression overlays in separate assets.
4. Run `python scripts/forge.py mission GUIDE NEW_OUTPUT_DIRECTORY`. This tries an unfilled cutout and a joint-bridged candidate, checks metrics, and retains the passing candidate with the lowest joint loss. Use the Pillow and CLI versions in [README.md](README.md).
5. Open the comparison, pose sheets, and decoded demo frames. Inspect silhouette, seam contours, overlaps, face and clothing in motion. Reject a visually broken candidate even if the numbers pass. Use [quality checks](references/quality.md) to trace the defect to ownership, pivot, depth order or underpaint.
6. Change one class of parameters at a time and write to a new directory. Keep the best valid run. As a starting budget, allow three focused annotation retries after the first candidate and stop once the intended motion passes both scored and visual gates. Record unsupported criteria, output paths, dependencies and the regeneration command.

For Paper VRM, inspect elbow close-ups, cuff movement and skirt or shorts overlaps together with the joint report. Local coverage and edge colors can change when parts legitimately occlude one another. Use the same pose suite when comparing iterations and treat normalized rest pose and posed reference fidelity as separate observations.

For a speech deliverable, run the [full-body motion suite](references/motion-suite.md). It validates visible control changes and packages the final voice and motion checks in one MP4.


For an anime 3D quality pass, inspect public specialist models with confirmed terms and record texture, mesh and shader evidence. Compare a licensed reference and the previous best artifact in the same camera and lighting. Fit major contours and examine eyes and hair at 45° and from the side before changing density. Use UV textures for original colors in MToon, and render an Unlit material control. Keep real and inferred views distinguishable. Run a low/mid/high tessellation comparison with the same shapes and shader. Stop on a stable visual improvement or a documented evidence gap. Keep the best verified VRM and record technical gates separately from qualitative or unassessed axes.

For a head-first external integration, check [external code and asset terms](references/external-research.md) and run the [head study](references/external-head-study.md). Verify the forward axis from facial landmarks, then compare the existing model, an unfitted donor and a fitted candidate in shared front, 45°, side and rear views. Hide hair and use clay and wireframe to isolate the face. Preserve UVs, weights and the shape-key list. Apply the fit to basis and morph coordinates in the same space and test closed lids and mouth opening. Treat profile depth inferred from a donor as a prior. Keep the production checkpoint until the new head passes visual, expression and independent VRM gates.

For hair-only multi-view refinement, reuse the last verified VRM and follow the [hair study and replay](references/multiview-hair.md). Align supplied views from independently checked landmarks, use alpha thresholds consistently for analysis, and treat occluded regions as estimates. Freeze non-hair payloads and compare clay, Unlit and MToon at matching cameras. Distinguish large shell geometry, directional locks and UV detail before reducing triangles. Review a narrow set of stills first and render motion for finalists.

Use the least costly model that can verify the current milestone. If two or three focused iterations stall, preserve the best artifact, command, evidence and unresolved diagnosis before recommending a specialist model. Return to a lighter model for routine builds and tests once the diagnosis and design are stable.

For rear hair comparisons, annotate root, boundary and tip separately. Check independent locks both with and without the cap in Clay so intersection seams can be distinguished from intended linework. Test inner-color UV coverage from the front and side before removing existing backing geometry. If both cap-only deformation and attached locks fail, save the baseline and compare shared-boundary or partitioned surface designs on a small area. [Rear hair handoff](references/rear-hair-handoff.md)

For a modular avatar milestone, check per-asset licensing and pin hashes before import. Select parts by category, anchors, scale and skin compatibility. Compare a minimally edited licensed base against the existing avatar under the same camera and pose, then introduce one swap. Preserve morph coordinates and UVs, and check the scalp seal and animated neck after swapping hair. Keep the existing generator available for a licensed asset's missing features. [Modular milestone and replay](references/modular-avatar-m1.md)

For image-driven part selection, retain source hashes and separate the observed front metrics, supporting-view agreement, and approximate catalog descriptors. Prune candidates for asset-level license and rig compatibility before ranking. Keep a licensed native fallback and report unresolved garment slots explicitly. [Selection checkpoint](references/modular-avatar-m2.md)

For a final illustrated-avatar review, freeze the delivered VRM and camera transform. Render the same head in Clay, texture-preserving Unlit and MToon. Inspect the neck opening, outline and hair lining from an oblique view before judging a portrait. Fit independent bindings to garment UV triangles and test the posed result. [Art-first finishing workflow](references/art-first-avatar.md#bindings-and-hair-lining)

For a social demo of a completed VRM, use the [vertical SNS replay](references/sns-vrm-demo.md). Preserve the source VRM, use the shared rig and camera path, and keep narration and visemes on one frame clock. Verify decoded streams and frame margins before delivery.

For an anime/NPR benchmark, keep the source VRM and rig fixed and render a licensed reference in the same renderer. Compare a texture-preserving Unlit control, Clay, a standard MToon change, and a geometry reference before increasing detail. Track lighting and tone mapping separately from the export. Publish the result for review on design, anime appearance, and technical axes. [Benchmark and replay](references/npr-benchmark.md)

When hair still reads as a rounded mass, compare low-density strand sections with the current shape under the same material profile. Keep the face, non-hair meshes and rig fixed. Validate the rear roots, hem and side gaps in Clay before adding line or highlights. [Mesh architecture, controls and review](references/anime-mesh-architecture.md)

For a neural mesh experiment, run a coarse local inference and inspect Clay, vertex color, and separated parts before baking or rigging. Keep unseen views out of inference if they are needed for evaluation. Reuse only shape cues that hold up against those views. [CPU TripoSR experiment and external methods](references/neural-3d-generation.md)

For part-based neural generation, keep masks and rectangular controls in the same crop frame. Compare depth from the side before accepting a clean front silhouette. Gate depth priors against registered artwork and preserve the existing mesh and rig outside the intended deformation. [Part masking, neural failure modes, and a bounded fit](references/neural-part-fitting.md)

For an art-first build, start with a license-checked avatar whose face, hair and rig work together. Adjust body proportions before adding clothes. Fit replacement clothing to mapped joint anchors and review exposed skin, old texture motifs and coverage through shoulder and leg poses. [The full-body Vivi study](references/art-first-avatar.md)

For native 2D face motion or recorded speech, use [the Keshin2D workflow](references/keshin2d.md). Run the pinned upstream stock-avatar smoke first. Keep the registered RGBA plate, masks and hidden paint independently reproducible. Test brows under the fringe, blink, five vowels and the range of head angles before using the rig in a video. Drive both animation and final audio from the same timing track.

For a full-body 2D rig that preserves existing artwork, follow [the layered workflow](references/fullbody-2d.md). Hash the exact source first. Assign visible pixels once, store completed regions separately, and compare static recomposition before meshing. Review actual sleeve coverage, limb orientation, facial directions and foot contact in rendered motion. Use a PSD interchange when decomposition needs separate hardware.

For a VRM locomotion review, run the same baseline and contact-constrained clips on both revisions. Check actual skinned shoe soles, layered shoulder visibility and fixed-step Spring Bone motion. [Authoring and evaluating walk/run VRMA](references/motion-suite.md#volumetric-vrm-10-walk-and-run)
