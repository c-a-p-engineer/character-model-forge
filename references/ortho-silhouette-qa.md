# Orthographic silhouette comparison

Run after you have exported the actual candidate and rendered the same orthographic views as your approved references. Supply matched-size RGBA masks with explicit alpha and compare identical pose, orientation, viewpoint, and scale first.

```sh
python scripts/ortho_silhouette_compare.py reference-front.png render-front.png --normalize-height
```

Repeat for the profile and rear. Raw IoU exposes registration and outline differences. The optional score translates the candidate to the reference's ground and horizontal bounding-box center, and applies a **uniform** height scale; it never independently stretches width. A large discrepancy between the scores invites a check of camera/pose/centering, not automatic acceptance. Thresholds are not universal. Disconnected ornamental parts, edge clipping, and ambiguous source poses must be reviewed. A high silhouette score cannot validate texture projection, identity, rigging, or motion: add an oblique render, verify distinctive accessories are unique, and inspect deformation separately.

The included regression tests cover identity, translation, a width error that survives normalization, and bad input.
