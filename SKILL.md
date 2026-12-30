---
name: character-model-forge
description: "Build, adapt, and validate editable visual models: humans, everyday objects, fictional robots, and animals. Route by subject, motion and deliverable; support real 3D, layered 2D, Paper VRM and private batch planning without forcing one rig on every subject."
---

# Character Model Forge

## Route first

Read [ROADMAP.md](ROADMAP.md) and the relevant subject skill, not all four by default. The folder is a shared checkout; keep relative references intact.

| Subject | Specialist | Typical rig / motion |
| --- | --- | --- |
| Human / anime humanoid | [forge-human](skills/forge-human/SKILL.md) | deforming skin, face, biped locomotion, cloth/hair |
| Everyday object / prop / furniture / vehicle prop | [forge-object](skills/forge-object/SKILL.md) | static, hinges, sliders, spin, assembly, wheels |
| Fictional robot / rigid mechanical character | [forge-robot](skills/forge-robot/SKILL.md) | rigid link tree, biped, quadruped, tracked/wheeled, articulated |
| Animal / biological creature | [forge-animal](skills/forge-animal/SKILL.md) | species-specific skeleton, gait, wing/fin/tail motion |

Choose by structure and intended use, not filename or appearance alone. A robot dog uses robot, a living dog uses animal; a humanoid in costume is human; a nonhuman mascot follows biological deformation or rigid articulation as appropriate. For hybrids choose a primary route and add only the exceptional component checks. Keep the same route for motion-only and material-only edits; do not rebuild accepted shape.

- Original art to actual 3D or substantial reconstruction: [reference-led modeling](references/reference-led-modeling.md). A standalone static GLB is not a billboard and needs no automatic rig. For a rigid robot, use mechanical construction first, adding reference matching when required.
- Explicitly flat or 2.5D: choose the validated PNG/Paper workflow below. For Paper VRM, existing VRM, or motion-only tasks, apply [shared VRM checks](references/vrm-workflow.md) only when required by the deliverable. No automatic humanoid mapping for nonhumans. For actual VRMA retarget/replay use [VRM Motion Transfer](skills/vrm-motion-transfer/SKILL.md).

## Common production workflow

1. Freeze the brief, approved source, source hash, rights, scale/view evidence and intended runtime. Separate inferred hidden geometry from observations. Record permitted private storage separately; do not commit private assets, third-party binaries, weights or bulky previews.
2. Define inner structure, attachment and motion restrictions, then block out primary volumes. Prefer editable parameters, accepted base assets and independent reusable parts. Freeze approved layers/parts; fit dependent parts to them. For a scoped repair preserve unrelated geometry, materials, weights, morphs and motion.
3. Model, rig if needed, and finish separately. Check the exported asset using [reference-led acceptance](references/reference-led-modeling.md#3-inspect-the-exported-asset-and-apply-the-right-gate), the specialist's motion cases, and [quality gates](references/quality.md). Render the actual export, not just its viewport. Static jobs skip animation unless requested.
4. Review independently if available; otherwise clearly separate build and self-review passes. Give reviewer the brief, original and actual renders without the builder's scores. Prioritize high-impact defects and compare before/after in fixed cameras. Correct one class of defect at a time; reject regressions and stop at agreed quality, budget or plateau. A simulator/validator score never substitutes for visible inspection.
5. Store the best verified candidate and reproducible source/checks, matched views, relevant motion demo, hashes, measured results and limitations. Do not promote a trial to the approved/default asset automatically.

**Detail review deliverables.** Do not rely only on a full-model turntable. Provide close-ups of each meaningful component or interface at a scale where defects are visible: front and rear seams, controls, attachments, hinges, underside, occluded/inner volumes, face/hair or species-specific details as applicable. Group and label views clearly. Where panels hide a modeled interior, show a separate inspection render with the panel hidden or an exploded/sectioned view, without modifying the delivered model. Explicitly mark omitted internals, simulated features, and controls that are visual-only. Avoid claiming that a rendered animation proves interactive operation.

**Prefer C++ for reproducible 3D modeling.** When procedural C++ can meet the required shape, quality, and regeneration checks, use it as the primary modeling implementation instead of Blender modeling or Blender Python. Keep the geometry generator and its parameters independently reproducible. Use Blender for import/visual QA, rendering, and authoring tasks that actually need it, such as manual sculpting, rigging, or a Blender-native add-on. Do not rewrite an established Blender workflow or override an explicitly requested tool solely to apply this default. If C++ cannot meet the requirements, record the concrete reason for the fallback.

## Batch planning for Dots

For several independent model jobs, use [batch production](references/batch-production.md) and its deterministic planning CLI. One brief per asset; classification, workflow, motion gates and output directories are expanded before execution. This is a planner, not a turnkey mesh generator or an authorization to start unlimited tasks. Parallelize independent jobs with bounded concurrency and a separate review pass; do not share writable model files.

## Guided 2D/Paper backend (existing verified path)

1. For a new 2D or Paper fixture, read [the mask and rig guide](references/rigging.md). Copy [the configuration template](templates/guide-v1.json) next to the input PNG. Annotate ownership boundaries, pivots, source-color samples and representative poses. Put plausible hidden paint and expression overlays in separate assets. If the required motion exposes large unpainted areas, follow the [independent-part workflow](references/rigging.md#when-a-cutout-is-no-longer-enough) instead of accepting a neutral-only cutout.
2. For the guided image pipeline, run `python scripts/forge.py mission GUIDE NEW_OUTPUT_DIRECTORY`. This tries an unfilled cutout and a joint-bridged candidate, checks metrics, and retains the passing candidate with the lowest joint loss. Use the Pillow and CLI versions in [README.md](README.md).
3. Open the comparison, pose sheets, and decoded demo frames. Inspect silhouette, seam contours, overlaps, face and clothing in motion. Reject a visually broken candidate even if the numbers pass. Use [quality checks](references/quality.md) to trace the defect to ownership, pivot, depth order or underpaint.
4. Change one class of parameters at a time and write to a new directory. Keep the best valid run. For the guided 2D/Paper pipeline, allow three focused annotation retries as a starting budget after the first candidate and stop once the intended motion passes both scored and visual gates. Record unsupported criteria, output paths, dependencies and the regeneration command.

For the guided 2D/Paper speech deliverable, use the [full-body motion suite](references/motion-suite.md). Volumetric face, garment and VRMA checks are routed by the shared VRM guide rather than being required for every model.

## Shared finish and curve tools

For shader, anime shading, or finish-only revisions, use the [stylized rendering guide](references/stylized-rendering.md). Compare one fixed mesh and camera under matched conditions before modifying geometry. Keep surface shading, face-specific shadow control, outline treatments and compositing separate; do not report a Blender preview as verified VRM portability.

For hair clumps, cables, tubes, trim, or bevel-profile shapes whose path drives their form, use [curve-based modeling](references/curve-based-modeling.md). Use Bézier guides to control centerlines and silhouettes, keep intentional straight edges, and validate thickness, overlap, and imported deformation separately.
