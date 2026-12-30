---
name: forge-robot
description: Model and animate fictional visual robots or mechanical characters, including bipedal, quadrupedal, tracked, wheeled and articulated limbs. Use rigid part hierarchy, visual articulation and clearance; not real-world mechanical or weapon engineering.
---

# Robot specialist

Read the [common Forge workflow](../../SKILL.md) if not already loaded. Use [procedural mechanical modeling](../../references/robot-procedural-modeling.md) first for new geometry and [rigid subject review](../../references/vrm-stylized-subjects.md#rigid-robot-or-mecha) for exported rig checks. This route is for fictional unarmed visual assets, not real-world machine design, attack systems, or engineering certification.

- Define readable purpose and silhouette, core volume and visual joint centers before shells. Build rigid editable modules around intended axes and contact surfaces; leave intentional gaps rather than covering articulation with intersecting decorations. Use C++ procedural geometry or the verified optional visual probes when fitting. Add detail only after static blocking passes the main views.
- Keep rigid panels owned by their respective local transform, with only expressly flexible inserts blended. Name joints, root, visual pivots, rest pose and independent detachable props. For a humanoid-shaped robot, do not assume human skin deformation or human joint constraints. No real hardware mechanics, control, load, targeting or weapon design.
- Select the motion family: biped = idle/step/turn/arm gesture; quadruped = stance, step cycle, turn and limb contact; wheeled/tracked = visible wheel/belt motion and turning; articulated = representative hinge poses, reach and return. Verify visual contact/support, panel gaps, interference and ground clipping over the sampled poses. A model for stills skips motion and rig.
- Compare silhouette, shells, bevels, joints, cavities, visible attachment and consistent materials in front/side/rear/oblique plus close-ups. Reopen exported GLB/Blend, verify frame/rig hierarchy and each requested animation clip. VRM is only appropriate if target mapping and required motion can actually be verified.
