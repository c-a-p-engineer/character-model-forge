/**
 * Compare two visible skinned meshes in their stationary anchor's frame.
 * Pass two THREE.SkinnedMesh instances with corresponding vertex order.
 * The caller must update each scene (including spring and skeleton transforms)
 * for the same animation frame before sampling.
 */
export function sampleRelativeVertices(mesh, anchor, ids) {
  const n = mesh.geometry.attributes.position.count;
  const vec = mesh.position.clone();
  const toAnchor = anchor.matrixWorld.clone().invert();
  return ids.map(i => {
    if (!Number.isInteger(i) || i < 0 || i >= n) throw new RangeError('Invalid vertex index');
    mesh.getVertexPosition(i, vec);
    return mesh.localToWorld(vec).applyMatrix4(toAnchor).toArray();
  });
}

export function measureMotionDelta(baseline, candidate, rootIds, tipIds) {
  if (!baseline.length || baseline.length !== candidate.length || !rootIds.length || !tipIds.length) {
    throw new RangeError('Expected aligned frames and non-empty anchor and moving-point groups');
  }
  const maxForFrame = (a, b, ids) => Math.max(...ids.map(i => {
    if (!a[i] || !b[i] || a[i].length !== 3 || b[i].length !== 3 ||
        !a[i].every(Number.isFinite) || !b[i].every(Number.isFinite)) {
      throw new RangeError('Invalid or unmatched 3D sample');
    }
    return Math.hypot(...a[i].map((x, j) => x - b[i][j]));
  }));
  let fixedMax = 0, movingMax = -1, peakFrame = 0;
  for (let t = 0; t < baseline.length; t++) {
    fixedMax = Math.max(fixedMax, maxForFrame(baseline[t], candidate[t], rootIds));
    const d = maxForFrame(baseline[t], candidate[t], tipIds);
    if (d > movingMax) { movingMax = d; peakFrame = t; }
  }
  return { fixedMax, movingMax, peakFrame };
}
