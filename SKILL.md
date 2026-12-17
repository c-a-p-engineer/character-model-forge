---
name: character-model-forge
description: Build, adapt and validate editable character models from original art, character sheets, or reference images. Use for volumetric 3D reconstruction (including static GLB), layered PNG rigs, Paper VRM, and rigged avatar work; select QA by intended use.
---

# Character Model Forge

1. Read [ROADMAP.md](ROADMAP.md) for the evaluation rubric. Confirm the asset license and record the source hash. Inspect RGBA, framing, overlap, drawing order and the limits of the intended motion.
2. Choose by desired geometry, not by file extension. For original art → actual 3D, or substantial shape reconstruction, start with [reference-led 3D modeling](references/reference-led-modeling.md), including for static GLB. A billboard is only for an explicitly flat result; layered PNG is for frontal animation. For Paper VRM, adapting an existing VRM, or motion-only tasks, use the [shared VRM workflow](references/vrm-workflow.md). For a new full 3D avatar, use the reference-led route first and apply VRM/rig checks only as required by the deliverable.
3. For a new 2D or Paper fixture, read [the mask and rig guide](references/rigging.md). Copy [the configuration template](templates/guide-v1.json) next to the input PNG. Annotate ownership boundaries, pivots, source-color samples and representative poses. Put plausible hidden paint and expression overlays in separate assets. If the required motion exposes large unpainted areas, follow the [independent-part workflow](references/rigging.md#when-a-cutout-is-no-longer-enough) instead of accepting a neutral-only cutout.
4. For the guided image pipeline, run `python scripts/forge.py mission GUIDE NEW_OUTPUT_DIRECTORY`. This tries an unfilled cutout and a joint-bridged candidate, checks metrics, and retains the passing candidate with the lowest joint loss. Use the Pillow and CLI versions in [README.md](README.md).
5. Open the comparison, pose sheets, and decoded demo frames. Inspect silhouette, seam contours, overlaps, face and clothing in motion. Reject a visually broken candidate even if the numbers pass. Use [quality checks](references/quality.md) to trace the defect to ownership, pivot, depth order or underpaint.
6. Change one class of parameters at a time and write to a new directory. Keep the best valid run. For the guided 2D/Paper pipeline, allow three focused annotation retries as a starting budget after the first candidate and stop once the intended motion passes both scored and visual gates. Record unsupported criteria, output paths, dependencies and the regeneration command.

For the guided 2D/Paper speech deliverable, use the [full-body motion suite](references/motion-suite.md). Volumetric face, garment and VRMA checks are routed by the shared VRM guide rather than being required for every model.
