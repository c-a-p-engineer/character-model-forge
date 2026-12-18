# Rigid and stylized VRM subjects

Use with the [shared VRM checks](vrm-workflow.md). These modeling decisions apply to the subject regardless of the selected backend.

## Rigid robot or mecha

For a new build or shape revision, start with [procedural mechanical modeling](robot-procedural-modeling.md). The checks below supplement that route for VRM and runtime motion.

- Design a coherent shell around the core silhouette before adding trim or surface detail. Check the helmet, collar and shoulder clearance in side and oblique views. A plate should read as part of the shell or have an intentional visible joint; replacing thick overlays with an integrated section often improves both shape and clearance.
- Place hinge axes and limits before polishing elbows, knees and wrists. When a surface is intentionally rigid, follow its owning bone; isolate bendable inserts from shell plates. In neutral, flex, walk/run and landing, inspect gaps and interference at panel extremes, rather than judging only the bone overlay.
- Check palm vs dorsum and thumb on the index side in final runtime coordinates. Verify arm-down, open and grip after reload; bind pose and a positive wrist proxy do not prove the thumb is correctly mirrored. Distinguish intended fitted contact from intersections when reporting. Reuse [VRMA comparison](../skills/vrm-motion-transfer/SKILL.md) for motion isolation, not mesh clearance.

## Mascot or creature

- Name the shape and expression cues that must survive a silhouette thumbnail. Preserve them when posing: e.g. tip a triangular ear forward/back rather than changing it to a round or laterally kinked substitute. Use body compression, timing and appendage follow-through instead of forcing human proportions or joints.
- Test only the moves that carry the personality, plus edge cases for the intended use. For active ears/tail or transparent/glowing shells, check front/side silhouettes and an off/on or extended/folded comparison in the actual viewer. If alpha sorting or emissive fallback matters, inspect it from front and rear.
- Decide which gestures fit a humanoid mapping and which need auxiliary bones, morphs or runtime animation. Record what survives export/retarget. Do not infer that tail or ear motion will transfer automatically with the human VRMA bones.

### Alternate outfits and detachable props

- When translating a design across stylizations, freeze the mascot's proportions, face and motion baseline. Transfer recognizable design cues (hair shape, palette, clothing and accessory silhouette) rather than the human mesh or full-body rig. Render the style variant from front, oblique and back, then replay a simple gesture on the unchanged rig.
- For a removable prop, keep the prop root distinct from the hand rig and from its visual effects. Give it an explicit hand socket and an independent detached transform. Name the controls and preserve an editable, unkeyed version if a separate demo keys attachment changes. If the prop has a visible resting effect and a moving effect, let the resting element remain visible when paused and allow both to be disabled independently of attachment.
- Verify attachment at rest and through motion by comparing the evaluated grip and socket transforms; then inspect fingers and visible intersections in the rendered frames. Verify detach, independent movement, reattach, paused appearance and effect-off in the actual delivery format. Constraints, drivers or effects that work in the authoring scene are not evidence that a VRM or GLB viewer reproduces them.
