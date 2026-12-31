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

## Contact wear: sculpt the displaced material
- Plan contact zones and travel direction before adding noise. Distinguish paint scuffs (color/roughness), fine scratches (normal map), impact dents (broad deformation) and close-up gouges (actual mesh). Avoid uniform white borders or repeated stamps across panels.
- For a ductile ploughed groove, sweep a cross-section along a Bézier path on the surface. Use tangent and surface normal to carry a stable transverse axis. Run local quad strips along the cut: intact surface → raised lip → groove wall → trough → wall → opposite lip → intact surface. Support the crests and trough with adjacent edge loops, taper width, depth and lip height at both ends, and terminate loops on low-curvature regions. Keep the underside intact. Avoid folded faces at tight bends.
- Visual starting profile: b(x)=(1+cos(πx))/2 for |x|<1, otherwise 0. With x = signed transverse distance / groove half-width and d = depth, displace along the outward normal by d·[-b(x)+f·(1.2b(2x+3)+0.8b(2x−3))]. The two asymmetric lips together have f times the trough area. f=1 is ideal local displacement; reduce f for material cut away or pushed ahead. Tune widths and rescale by measured section areas. These are art controls, not universal material constants. Paint loss alone needs no metal lip.
- Check the actual mesh in wireframe and untextured grazing light from both directions. Inspect section areas, ridge highlights, path ends and intersections, then reopen the exported asset and check at close and full-body distances. Report geometry separately from shader detail.
- Reference: [A Finite Element Approach to Modeling Abrasive Wear Modes](https://doi.org/10.1080/10402004.2016.1206647).

## Articulated armor clearance (visual animation)
- Keep a comparison copy. Separate rigid shells, pivot hardware and sliding guides before batching meshes. Preserve group names and pivots. Inspect the same camera and motion before and after changes.
- Prefer local trimming or repositioning for persistent clashes. If that exposes a joint, compare a fixed cover, rotation only, then a short slide coupled to rotation. Drive each side from its own joint angle, clamp travel, and keep the pivot visually connected. Do not add motion where a simple cut works.
- For a stepping biped, test the front apron against thigh lift, the side guard against outward swing, and the shin against both knee and toe at peak lift and landing. A sliding shin can create new knee clashes; try a shorter fixed cuff and toe pitch during swing. Recheck floor contact, including toes and heels.
- Bake the clip, reopen the export and sample every frame. Copy world matrices per sample, never retain references to mutable transforms. Cull by bounding boxes, then test triangle surfaces with BVH. Log unique colliding group pairs, frames per pair and worst frame. Compare variants at identical timing with the same exclusions. Check new neighbors after each fix.
- Document intentional joint exclusions. Zero sampled surface intersections does not rule out containment, same-group clashes or between-frame contacts. Inspect supports, gaps, worn edges and highlight continuity in motion; repeat for each new clip.
