# Check secondary motion at the visible vertices
A moving bone does not prove the hair mesh is weighting to it. Compare actual
skinned vertices in a shared head-local frame, with the same pose and fixed
physics timestep in a baseline run and a spring-enabled run.

1. Update world matrices, advance the spring runtime, and update the skeleton.
2. Sample corresponding root and tip vertices with `sampleRelativeVertices`.
3. Run `measureMotionDelta` on both sequences. Root motion above your tolerance
   means the attachment slipped; nonzero tip motion with a stable root confirms
   secondary deformation and identifies a frame to inspect. Output is in mesh
   units, normally meters in VRM.
4. Render the entire lock from at least front, side, and above or below. For
   collision, measure against the head geometry and inspect neck, nearby strands,
   and clothes separately. Root/ tip distances alone do not establish clearance.

The code assumes identical vertex correspondence. Do not compare a remeshed pair
by index. Inspect rest pose and strong motions, including return-to-rest, before
reusing the rig in another viewer. This is a reviewer helper, not a VRM exporter
or a complete collision / motion acceptance test.

Run with `node --test scripts/paper_viewer/spring-motion-review.test.mjs`
after the standard Paper Viewer toolchain is installed.
