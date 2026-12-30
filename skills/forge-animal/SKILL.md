---
name: forge-animal
description: Model and animate animals and biological or stylized nonhuman creatures with species-specific body structure, joints, gait, wings, fins or tail. Not for rigid robot animals or generic humanoid motion.
---

# Animal specialist

Read the [common Forge workflow](../../SKILL.md) if not already loaded. For reference-led animals use [reference-led modeling](../../references/reference-led-modeling.md), and for stylized creatures [mascot/creature guidance](../../references/vrm-stylized-subjects.md#mascot-or-creature). Existing Forge organic tests verify blockout, not turnkey animal generation.

1. Determine species or approved creature design, characteristic silhouette, mass distribution, head/neck/spine/limb or wing/fin layout. Mark hidden anatomy as inferred. In a stylized animal, preserve its signature features rather than forcing a human proportion or rig. Use lawful reference material and an accepted base if appropriate; compare it before committing.
2. Establish the inner joint chain then surface masses and joints. Construct and validate the base before fur/feathers/scales, ears, tail or accessories. Keep these distinct when motion requires it; use curves for tapered appendages and separate fur/feather groups if needed. Check face, jaw and eyes as required by species, not a universal human expression set. For symmetry use a center plane only where the design is actually symmetric.
3. Choose locomotion by morphology. Quadruped: walk/trot/run only when requested, foot plants and sequencing, shoulder/hip/spine and paw contact. Bird: wing folding/flap and takeoff/landing if needed; inspect wing/feather layering and limb contacts. Aquatic: body/fin/tail phase and turns, inspect fin deformation and avoid human leg motion. Crawling/other creatures: derive support and timing from the brief. Idle breathing, ear/tail and head orientation are optional secondary motion; no human VRMA gait by default.
4. Inspect body contour, joint deformation, loss of volume, unintended intersections, appendage folding and ground or environment contact in relevant frames. Cross-check views of restored surfaces including back/underside, head detail, feet/wings/tail. Test rig/weights only if animated, actual export reload and target runtime; use editable Blend or GLB for nonhumanoid rigs by default. Do not claim a biomechanical simulation from animation QA.
