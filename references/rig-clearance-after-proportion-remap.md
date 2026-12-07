# Verify clearance after a rest-space remap

Re-fitting an avatar to orthographic references changes the clearance at the joints. A prior pass is not evidence for the new revision. Verify the exact version that will be shipped, from near-neutral to bounded combinations of yaw, pitch and roll, then sample representative clips.

1. Separate designed overlaps (for example a pin inside its sleeve) from forbidden pairs (for example a head shell vs. a shoulder guard). List both the selected meshes and the sampled degrees in the report. Do not infer full-joint clearance from those samples.
2. Evaluate the deformed meshes at each sample in the same world coordinate system. Reject disjoint AABBs first; then check BVH triangle overlap. For closed meshes only, when the surfaces do not meet, check for full containment using point-in-mesh ray parity; a nearest-normal sign on its own can misclassify proximity as containment. If no robust containment predicate is available, report surface intersections only. Near grazing boundaries, vary the ray direction and/or treat the result as inconclusive.
3. Keep representative camera angles and check the frames visually. A positive numeric clearance does not rule out silhouettes projecting onto each other. A sole-plane correction also does not demonstrate foot locking or friction; report those separately.
4. Record frames/samples, intended tolerances, and exact asset revision. Rerun after changing either bind transforms or geometry. Re-import the exported avatar and verify mapped bones and morph targets independently from Blender.

References: [Blender BVHTree API](https://docs.blender.org/api/current/mathutils.bvhtree.html), [VRM humanoid mapping](https://vrm.dev/en/vrm1/humanoid/). This is a general review recipe, not a continuous collision guarantee.

## Also test the connections that must not open

A zero-intersection report can hide a floating joint. Define an ordered connection chain (for example, body seat → stationary pin → moving socket → shell) and list permitted assembly overlap separately from unintended armor collisions. Test it in neutral and again at the same poses used for clearance.

For closed meshes with a known central witness line, ray-cast along that line on the evaluated meshes. Collect paired entry and exit points, or explicitly account for a known start point inside the object. Intersect each adjacent pair's occupied intervals and reject a missing interval or a nonpositive overlap. Avoid a probe exactly on a triangle boundary, record the probe and the smallest overlaps, and use additional probes if the shape can separate off-axis. This proved useful for a seat and socket that visibly detached after a shell redesign. It is a sampled connection witness, not a guarantee of mechanical strength, structural safety, or continuous contact across all possible poses.
