# Localized profile depth for sectional meshes

When an orthographic source defines axial contour depths, do not stretch a whole elliptical ring to capture a local protrusion. Use a smoothed front/back envelope for the ring, then apply the observed contour deviation with a facing-dependent falloff. This keeps the axial constraint and reduces shear in oblique projections. `localized_depth` assumes consistent section orientation, depth increasing toward the back, and a separate source for both observed and smoothed envelopes. It is experimental and does not recover occluded depth or fix texture ownership, seam topology, skin weights or joint motion. Inspect front, matched oblique, and profile renders together and keep the same orthographic setup across candidates.

Synthetic tests cover the two axial bounds, lateral stability, neutral ellipse and invalid intervals. No character assets or project parameters are included.
