# Procedural mechanical modeling for robots and mecha

Default Forge route for new rigid mechanical assets and substantial geometry revisions, with or without art. Applies to static GLB, animation and VRM; a material-only or retarget-only request does not trigger a rebuild. This is a workflow for **fictional visual assets**, not a real-machine design, safety certification, or weapon engineering guide.

## 1. Derive the shape from a job

- Name the subject, one representative scene and the silhouette cue that should identify it from a thumbnail. Write the causal chain: **job → what it must appear to do → inner structure and range of motion → external shape**. For an unarmed rescue prop, for example, visual weight belongs at the stance and torso; a clear side opening can communicate where a rescue module docks. Preserve recognizable reference contours when art is authoritative, and label hidden volumes as inferred.
- Before surface detail, produce front, profile and rear sketches or blockouts for the skeleton, major volumes, pivots and stance. Record model units, forward/up axes and assumptions. Look at the hips-to-foot relationship and contact plane under neutral and representative loads *as visual poses*; proportions or foot contact are not measured physical stability.
- Assign each joint, socket and module to a named owner and local frame. Define axes, rest pose, representative poses, intended contact pairs and which gaps must remain clear. Decide what should be visible from outside (seams, recessed access, articulation) and what should stay behind the shell; every prominent line should have a readable reason.

## 2. Build the surface from editable parameters

- Build inner volumes and attachments before wrapping armor. Use cross-section lofts, splines, swept profiles, or solid operations according to the shape. One useful default: place dimensioned superellipse sections on a part-local axis and interpolate section size, offset and roundness; use shared vertices and consistent winding between sections. Do not substitute a stack of unrelated boxes for a continuous silhouette.
- Prefer a continuous wrap from front to side where the part is intended to be one shell. Separate only at intended articulation, access or module interfaces. Create pockets as actual recessed geometry with a bottom; reserve through-openings for explicit design intent. Make a handle read as part of the surface rather than a block stuck onto it, and show the recess in an oblique view and a section. Keep seams where real movement must read.
- Distinguish envelope, separate hardware and detailing in the source. A fictional intake or exhaust should visually relate to a volume or route in the model, not be scattered decoration. Do not infer airflow, sealing, load capacity or safety from plausible-looking geometry.
- Keep a build-local parameter file or equivalent source for profiles, station dimensions, seams, axes, module transforms, tolerances and per-part evidence. Record the actual backend and commands; C++ is required only if the brief says so. A one-part shell prototype plus a section is cheaper to review than polishing a whole first export.

## 3. Use evidence appropriate to the deliverable

| Check | Acceptance evidence |
| --- | --- |
| Silhouette and material | Matched front/side/rear/oblique renders of actual exported files; compare against reference or approved blockout and previous best. Verify close-ups against the purpose and keep before/after cameras fixed. |
| Shell and recess | At least one section of each representative construction type; confirm that a recess is a mesh depression, does not become an unplanned hole, and has the intended boundary/edge incidence. Check finite vertices, degenerate faces, face direction and intended shell closure. |
| Contact and articulation | Evaluate intentional contacts separately from unintended intersections. For a rig, test representative joint extrema and a motion sweep plus required poses; inspect arm-down and bent clearance, shoulders/collar, knees/ankles, access zones and moving module sockets. For a still, report only poses tested and don't claim dynamic clearance. |
| Modules and export | Verify rest and deployed variants in the actual file/viewer when requested. If a module is detachable, check its socket, detach/rejoin and independent pose. Reload delivered GLB/VRM; pair numerical checks with images. |

Save stable checkpoints separately. Fix meaningful defects one family at a time, rerender and reject regressions. Report changes, scope, evidence, tool version, regeneration steps and untested conditions. Reusable lesson: replacing a shin's front and side plates with one tapered loft and a blind hand pocket can improve continuity; it does not require applying the same cross-section to chest, shoulder and thigh. Do not claim proof of manufacturing feasibility, impact resistance, balance, cooling or dust resistance from asset QA.
