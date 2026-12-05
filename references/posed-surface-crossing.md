# Posed surface crossing diagnostic

Use `countCrossings` in `scripts/paper_viewer/crossing.mjs` with corresponding triangle indices and **actual posed** mesh positions in one common coordinate system. Record the count and number of sampled poses with crossings for each monitored mesh pair. A crossing count is a number of triangle pairs, not a penetration depth or quality score; use it to locate poses and inspect the actual render. Compare identical pose sequences before and after a change, include rest as a control, and separate intended attachment overlap from new clearance problems.

The broad phase uses axis-aligned bounds and the narrow phase detects edges traversing the interior of a nonparallel triangle. Coplanar or exactly boundary-only contact, full containment without a crossing, poses not sampled and in-between frames are outside scope. A zero count is not a watertight collision proof. Do not use it as a runtime collision engine.

Run `node --test scripts/paper_viewer/crossing.test.mjs`. No added package dependencies.
