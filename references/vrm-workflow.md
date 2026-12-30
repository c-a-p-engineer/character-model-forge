# VRM workflow: shared checks, then subject-specific modeling

Use this page for VRM work. Select **how the asset is built** separately from **what is being modeled**. A robot can be flat or volumetric; using a humanoid rig for a robot does not turn it into a human anatomy task.

## Common acceptance and scope

1. Record the reference, license and provenance. Choose either a permitted **base-model adaptation** or **new mesh/rig/materials**. A re-export or recolor of a base is still an adaptation. For an original build use permitted references as evidence; do not silently reuse their mesh, textures, skeleton or expressions. Record ambiguous views and keep the source and the last accepted export unchanged.
2. Set an evidence gate for the intended use: neutral front, oblique/profile (and rear for volumetric silhouettes), then target-specific poses. Keep camera, framing, lighting and pose fixed for before/after renders. Use only the motion and expression checks required by the brief; for a still mascot, a full human gait suite is not a default.
3. Export a separate candidate and reload the actual VRM in an independent viewer. Check the target version, humanoid mapping (when required), material/render mode, expression bindings and spring motion (when used), and preserve or explicitly approve metadata/license changes. File validation, joint-level checks and visible mesh checks answer separate questions. Do not claim collision-free motion from one pose or glTF validation.
4. Inspect the exported mesh in the poses that expose its risks: contacts, gaps, clipping and readability. If the result drifts, isolate geometry, weights, motion, or shading before changing the next layer. Deliver the observed checks and limits, a comparison, and the original build inputs needed to reproduce the export. Separate a preview clip from motion that is actually shipped in an animation asset.

## Select the implementation lane

- **Flat illustration / deliberate 2.5D result:** [continuous Paper VRM backend](paper-joints.md). Use its representative joint suite and [expression / speech preview](paper-vrm.md) when requested. Check alternate angles only within the supported look; Paper VRM is not a volumetric reconstruction.
- **Volumetric edit or original 3D mesh:** take the subject guide below. Use an existing permitted base or a dedicated modeling path as appropriate; Forge does not provide a proven turnkey original-human generator. [Deformation and walk/run](avatar-deformation.md) owns weight, seam and locomotion utilities; [ortho silhouettes](ortho-silhouette-qa.md) owns the aligned geometry comparison.
- **Experimental organic blockout:** [CPU implicit sculpting](sculpting.md) compares hard/smooth union and coarse/fine sampling on a static mascot. Select only for organic transitions before topology/rigging; not a turnkey VRM or image reconstruction path.
- **Experimental rigid geometry:** [Forma probe](forma.md) only when its independent output can be compared and its runtime is reviewed. Do not put it on the default path.
- **Only retargeting or comparing motion:** [VRM Motion Transfer](../skills/vrm-motion-transfer/SKILL.md) owns synchronized VRMA replay and joint metrics. Keep the same clip bytes and timestamps. It is not a character builder or automatic mesh-interference test.

## Reference-led volumetric build and critic loop

For original art → actual 3D, start at [reference-led 3D modeling](reference-led-modeling.md) for the source hierarchy, appearance acceptance and delivery record; use the steps below for implementation and add only the VRM checks the deliverable requires. A static volumetric GLB need not acquire a rig, expression set, or VRM metadata.

1. Select by shape and runtime: dimensioned procedural geometry for rigid parts; compare implicit sculpture, permitted base adaptation or an optional reviewed image-to-mesh generator for organic shapes. Hybrid builds are valid. Generator output is a candidate, not rig-ready. No mandatory GPU, paid API or unreviewed package.
2. Measure before modeling. Prefer separate, aligned orthographic front, profile and rear images with matching pose and scale, no obscuring props. Label view direction, verify rear is not a duplicate front. Record source hashes, units, silhouette ratios, landmarks, part extents, attachment coordinates and tolerances in existing build guidance or build-local JSON. Separate observed 2D coordinates, derived ratios, supplied dimensions, inferred depth and unknowns; do not invent physical units from uncalibrated art. Resolve conflicting views by documented priority or clarification for material ambiguity.
3. Build coarse-to-fine by semantic part. Freeze shape language and attachments, block out before adding detail. Keep reproducible stage scripts and accepted checkpoints. Patch one failing region/mechanism at a time; compare the assembled model for regressions. Measure intended contacts, gaps, penetration and clearance separately; zero gap is not universal for articulation.
4. Review matched front/profile/rear/oblique renders with fixed framing, camera and light. Reuse silhouette and portrait tools. If a separate reviewer is available, give it reference, actual renders, intended use and criteria, not builder scores. Request at most five high-impact findings with region/view, observed-versus-target evidence, proposed local correction and confidence; quantify only measurable differences. Otherwise separate build/review passes and label self-review. Technical gates and visible defects override aggregate scores. Retain best valid checkpoint; use existing quality/budget/plateau limits.
5. Before rigging, orient/scale once, check ground contact and normals, preserve raw mesh and produce a separate cleaned/retopologized candidate. Separate semantic/material/deformation parts; check reduced geometry, silhouette, UVs and baked texture against source. Preserve deformable joint, eyelid and mouth loops. Derive rest joints from landmarks, flag inferred positions; normalize local skin weights. Rigid props may follow one bone; sleeves, shoulders and wrists may need blended influences. Never apply blanket zero arm weights to all garments or full hand weights across wrists.
6. Verify actual delivery format in independent viewer; consistent rest pose and motion clip, foot displacement during planted phases, loop discontinuity, garment/hair penetration, expression timing, humanoid mapping and spring motion as applicable. Mixamo names or FBX export alone do not validate VRM.

### Optional Blender execution

Prefer headless stage scripts for reproducibility when available. Example: `blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python stage.py`. Use reviewed scripts, explicit inputs/outputs and copies of saved scenes; retain version, logs and render evidence. Live MCP is optional for exploration, not a baseline dependency: review security boundaries, use trusted local bridge/scene, begin read-only, keep secrets out, inspect scene after timeouts before retrying mutations, and freeze successful steps into scripts. Do not assume bridge port, version, model brand or token-cost advantage.

Sources: Semichenko, *How to Make 3D in Blender With Claude: Full Setup, 13 Rules and Every Prompt* (Nov 26, 2026; text supplied by project owner; [associated post](https://x.com/semichenkko/status/2125607927939551327)); [Blender Lab MCP](https://www.blender.org/lab/mcp-server/); [command-line manual](https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html). Distilled guidance, not a validated generator-to-VRM pipeline. Article-specific model rankings, costs and universal thresholds are not Forge evidence.

## Load only the relevant subject guide

| Subject | Read |
| --- | --- |
| Human / anime-style human, including a human in a costume | [Human specialist](../skills/forge-human/SKILL.md). |
| Robot / rigid segmented mechanical body | [Robot specialist](../skills/forge-robot/SKILL.md). |
| Object / prop | [Object specialist](../skills/forge-object/SKILL.md). No humanoid rig by default. |
| Animal / biological creature | [Animal specialist](../skills/forge-animal/SKILL.md). No humanoid gait by default. |
| Mascot / creature led by a non-human silhouette | [Rigid and stylized subjects](vrm-stylized-subjects.md#mascot-or-creature): shape language, expressive appendages and interaction. |

For a hybrid, use the main subject and add only the checks for the exceptional part: e.g. a human face on a rigid body uses portrait review for the head and mechanical clearance for the limbs. Keep character-specific thresholds with the build, not in this shared page.
