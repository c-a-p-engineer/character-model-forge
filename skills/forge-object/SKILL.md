---
name: forge-object
description: Create, adapt and validate static or articulated visual props, furniture, products and non-character vehicle props. Use object-specific measurements, pivots, assembly and material tests; not biological or autonomous robot rigging.
---

# Object specialist

Read the [common Forge workflow](../../SKILL.md) if not loaded. For fidelity to supplied images use [reference-led modeling](../../references/reference-led-modeling.md). For an invented object use a dimensioned brief, silhouette and usage scene; don't invent real dimensions from an uncalibrated illustration.

1. Separate the functional-looking core, outer surfaces, detachable parts and material slots. Record units, axis, object origin, ground/contact planes and each intended mating surface. Establish the main dimensions and proportions before bevels, labels or texture. Keep deliberately straight edges and round parts parametrically editable.
2. Use C++ procedural mesh generation when suitable, or a reviewed rigid geometry backend for dimensioned forms, and [curve-based modeling](../../references/curve-based-modeling.md) for profile/sweep/fillets. [Forma](../../references/forma.md) and small-part [Bob](../../references/robot-procedural-modeling.md#choose-bob-for-individual-rigid-parts-blender-for-the-assembled-asset) are optional visual modeling probes, not universal tools. No hardware certification claims.
3. For an object that moves, define independent named local pivots, parent tree, permitted visual travel and contact/clearance before detail. Solid parts follow one rigid transform; flexible material is a separate explicit component. Verify open/closed and intermediate poses for hinges/sliders, spin/travel for wheels or other rotating parts, and detach/reattach if relevant. A static asset does not need bones, human expressions or gait.
4. Check the actual exported file: front/side/rear/oblique, underside if relevant, scale, axis, normals, intended closed surfaces, material separation, labels and small details, contacts, unintended intersections. Compare all moving limits and inspect a motion clip only if requested. GLB or editable Blend is sufficient unless the brief requires another verified format.

Example jobs: an adjustable desk lamp uses hinge rotation; a drawer uses a slider; a train visual asset uses wheeled motion only if requested. These are visual props, not instructions to manufacture or control real machinery.

For review, include close-ups of controls, seams, attachment points, underside and any intentionally modeled interior. Check visually apparent switches/buttons and record whether each is decorative, keyed in the demo, or actually interactive in the delivery runtime. Opening or hiding a cover for inspection must not change the saved product. Do not imply omitted electronics or hidden parts exist. For articulated export verify that all required joint channels play together in the intended clip, not merely that each separate animation exists.
