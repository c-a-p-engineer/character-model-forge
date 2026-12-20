# Reference-led 3D modeling

Use for a real 3D asset based on original art or a character sheet, including static figures, props, creatures, game characters, and avatars. A delivery format is not a modeling method. Do not route a static volumetric GLB to a billboard, or require stream-tracking on a figure for stills. This is a build and verification workflow, not a guarantee of automatic reconstruction.

## 1. Establish the reference contract

- Freeze original inputs, record rights and source hashes, and use a fresh work directory. Keep approved drawings separate from generated, estimated or otherwise non-authoritative views. Ask before generating new references if the project requires approval; record any approved generated views as inferred, not ground truth.
- Identify the features that make the original recognizable, and put them ahead of low aggregate error. For a face-led character, use the approved face close-up for eyes, expression, cheeks and hairline, and the matching-pose turnaround for proportions, side/rear volume, clothing and attachments. Other subjects may have a different defining view or part. Document conflicts and select a priority per feature. Where only one view exists, mark unseen sides as inferred and still check them for believable shape.
- Record view, pose, scale, landmarks and outlines with units and uncertainty. Do not derive metres without calibration. Compare pixels only at a stated resolution and locked camera; illustration inconsistency, stylized perspective and annotator uncertainty can preclude exact matches. Keep subjective drawing/appeal judgments separate from objective model measurements.

## 2. Build by part and preserve the best checkpoints

- Start with volumes, silhouette and connections. Pick a backend from the [volumetric workflow](vrm-workflow.md#reference-led-volumetric-build-and-critic-loop) and load the appropriate [subject guide](vrm-workflow.md#load-only-the-relevant-subject-guide). Use C++ if requested; it is not a general requirement. Keep editable geometry, surface color, rigging and export steps separable. A projected drawing can be a study or explicitly flat asset, not a substitute for geometry when the brief calls for full 3D.
- When a permitted single illustration is available and the deliverable benefits from a quick organic volume study, use the [optional TripoSR CPU blockout](triposr-blockout.md) before rebuilding deformation-ready geometry. Treat it as a candidate alongside from-scratch modeling. Skip it for no-reference briefs, an explicit no-generator requirement, rigid mechanical parts, minor edits, or an already accepted base.
- For a face-led character, lock the best export for the defining view before refining depth. Compare cheek/jaw continuity, eye/eyelid depth, nose and smile from both obliques and above; isolate hair or temporarily render neutral material when it hides the cause. Resume the normal material pass before grading. For hair, check roots and parting, gaps, thickness/taper, contacts around the face and ears, and the back silhouette. For other subjects substitute their signature features and joint/attachment risks.
- Change one hypothesis per trial when practical. Compare identical angles, poses, lighting and composition against the best accepted export. Record the reason and outcome, including regressions and discarded trials. Keep an improvement only if it helps a defining feature or required use without losing a higher-priority property. Stop at the agreed gate, budget, repeatable plateau or blocker, not a loop count or an unsupported pixel claim. Do not relabel the first export as final without at least one evidence-based review.

## 3. Inspect the exported asset and apply the right gate

Use a separate reload of the actual delivery artifact. Save a matched contact sheet, selected detail crops, and, where useful, overlay and landmark/silhouette results. Include neutral defining view, both obliques, profile and rear; use high/low angles when a shape may fail there. For a face-led asset, prioritize oblique-above close-ups of both eyes, cheeks, hair roots and ears. An on-screen comparison aids diagnosis; never retouch a render to hide defects. Keep before/after lighting, camera, resolution and pose fixed. Review changes beyond one benchmark pose.

| Intended use | What to check in addition to shape, identity and actual file reload |
| --- | --- |
| Static figure, illustration prop, display asset | Materials, normals, surface continuity, contact/clearance and target viewing angles. No rig required. |
| Game or animated asset | Target runtime import, geometry/texture budget, required poses or clips, weights and joint/prop/clothing clearance under those poses. |
| Facial animation or VTuber avatar | Mid and full blinks, eyes/gaze and specified speech and expressions, in neutral and turned/tilted head poses. Check lids against iris/sclera, mouth and cheek continuity, hair/neck/garment intersections. If live tracking is required, test the target application separately. |
| VRM delivery | [VRM-specific gates](vrm-workflow.md#common-acceptance-and-scope): humanoid mapping, expressions, metadata and springs as applicable; reload the actual VRM. A rigged GLB is not verified VRM. |

Use the [general quality checks](quality.md) and [aligned silhouette method](ortho-silhouette-qa.md) as applicable. For a substantial build, give an independent reviewer source, actual export renders (not only the modeling viewport), intended use and criteria without builder scores. Ask for view, part, severity, observed evidence and local fix. If there is no separate reviewer, explicitly label the distinct self-review pass. Identity drift, visible geometry failures or untested required functionality block a final-quality claim regardless of a score. Record untested conditions and present a usable prior candidate if it is the better result.

## 4. Deliver a reproducible result

Rebuild from the delivery source with recorded tool versions, reload the cleaned export, and run the format validator or report its unavailability. Verify the named files, byte sizes and hashes. If using a lighter version, compare the actual lighter export in the same views and checks relevant to its use. Supply the export, editable inputs/source, build command, comparison views and known limits; provide a viewer when requested. Record evidence in the [build and review record](../templates/reference-led-model-review.md). Keep any private references and character-specific measurements outside the public skill.
