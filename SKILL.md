---
name: character-model-forge
description: Generate and validate an editable character model from a reference illustration. Use for CPU/headless character part extraction, layered PNG rigs, reference comparisons and bounded motion QA.
---

# Character Model Forge

1. Read [ROADMAP.md](ROADMAP.md) for the evaluation rubric. Confirm the asset license and record the source hash. Inspect RGBA, framing, overlap, drawing order and the limits of the intended motion.
2. Choose a backend based on the delivery format and motion. Use layered PNG for frontal animation. For a VRM deliverable, use the [continuous Paper VRM backend](references/paper-joints.md) and its joint motion review. Use a single neutral billboard when articulation is dispensable.
3. For a new fixture, read [the mask and rig guide](references/rigging.md). Copy [the configuration template](templates/guide-v1.json) next to the input PNG. Annotate ownership boundaries, pivots, source-color samples and representative poses. Put plausible hidden paint and expression overlays in separate assets.
4. Run `python scripts/forge.py mission GUIDE NEW_OUTPUT_DIRECTORY`. This tries an unfilled cutout and a joint-bridged candidate, checks metrics, and retains the passing candidate with the lowest joint loss. Use the Pillow and CLI versions in [README.md](README.md).
5. Open the comparison, pose sheets, and decoded demo frames. Inspect silhouette, seam contours, overlaps, face and clothing in motion. Reject a visually broken candidate even if the numbers pass. Use [quality checks](references/quality.md) to trace the defect to ownership, pivot, depth order or underpaint.
6. Change one class of parameters at a time and write to a new directory. Keep the best valid run. As a starting budget, allow three focused annotation retries after the first candidate and stop once the intended motion passes both scored and visual gates. Record unsupported criteria, output paths, dependencies and the regeneration command.

By default, new VRM 1.0 exports are author-only for avatar use (`VRMC_vrm.meta.avatarPermission = "onlyAuthor"`). Verify that output metadata lists the actual model authors supplied or approved by the user, not the tool or operator by assumption. Use `--author NAME` for custom Paper VRM rigs (repeat for co-authors). Keep commercial use, modification, and redistribution separate from avatar permission; do not broaden those terms by inference. See the [output policy](README.md#license).

For Paper VRM, inspect elbow close-ups, cuff movement and skirt or shorts overlaps together with the joint report. Local coverage and edge colors can change when parts legitimately occlude one another. Use the same pose suite when comparing iterations and treat normalized rest pose and posed reference fidelity as separate observations.

For a speech deliverable, run the [full-body motion suite](references/motion-suite.md). It validates visible control changes and packages the final voice and motion checks in one MP4.

For experimental volumetric geometry only, see the [Forma probe](references/forma.md). Use it only with a reviewed local executable; do not replace the current VRM path or claim validated geometry without real engine and visual checks.

For a reference-led 3D face edit, follow the [portrait and tracked-expression review](references/portrait-review.md). Keep one baseline registration; inspect the pigment mask and the unmarked renders. For changes near skinned seams or limbs, use the [boundary and VRMA checks](references/avatar-deformation.md) and replay identical motion on both avatars.

## Handoff gate for a volumetric VRM

- Inspect the silhouette in more than one view before detailing. For rigid shells, keep one continuous exterior per moving segment and check [recesses and panel transitions](references/design-load-bearing-shell-visual-language.md). Treat a material comparison separately: hold model, pose, color (when comparing shaders), camera and lighting fixed.
- Reload the delivered VRM in an independent runtime. Check [T-pose, elbow and hand orientation](references/continuous-rigid-limbs-motion-gates.md) with the runtime's neutral, arm-down and grip poses. Validate the actual authors and avatar permission in the same file. A successful Blender preview or glTF validation does not establish that retargeted idle poses behave correctly.
- For any supplied walk, run or jump, sample contact, swing or flight, and landing where applicable. Compare [stance drift, floor clearance and unwanted shell contact](references/foot-plant-drift-gate.md) independently. Record which motions were verified in the exported runtime versus Blender only; do not claim universal collision safety.
- Hand off the versioned VRM, editable source or rebuild steps, and a visual check. Label motion separately as an authoring clip, separate VRMA or preview video; a video is not animation inside the VRM. Name any intended viewer that was not tested.

To reuse and compare a VRMA on two different humanoid rigs, use the separate [VRM Motion Transfer skill](skills/vrm-motion-transfer/SKILL.md). It does not replace the mesh-contact checks above.
