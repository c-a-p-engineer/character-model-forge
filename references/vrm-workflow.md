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

## Load only the relevant subject guide

| Subject | Read |
| --- | --- |
| Human / anime-style human, including a human in a costume | [Human-avatar modeling](vrm-human.md). Open the portrait and deforming-garment references only for the requested changes. |
| Robot / rigid segmented mechanical body | [Rigid and stylized subjects](vrm-stylized-subjects.md#rigid-robot-or-mecha): joint axes, shell clearance, hands and stance. |
| Mascot / creature led by a non-human silhouette | [Rigid and stylized subjects](vrm-stylized-subjects.md#mascot-or-creature): shape language, expressive appendages and interaction. |

For a hybrid, use the main subject and add only the checks for the exceptional part: e.g. a human face on a rigid body uses portrait review for the head and mechanical clearance for the limbs. Keep character-specific thresholds with the build, not in this shared page.
