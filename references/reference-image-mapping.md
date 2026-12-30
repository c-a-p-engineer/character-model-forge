# Reference image mapping onto real 3D geometry

Use when an approved illustration has distinctive facial features, painted patterns, cel colors or small markings that a plausible 3D model does not yet reproduce. First read [reference-led modeling](reference-led-modeling.md) and the appropriate subject skill. This is a measured procedural improvement route, not monocular 3D reconstruction, a billboard, a flat image on a quad, a universal shader, or a guarantee of exact appearance in unseen views.

## 1. Freeze the evidence, build a semantic map

Keep the unchanged original, source hash, permission scope, view order and model checkpoint in the **project workspace**, never the public skill. Store reference camera calibration (or explicit estimate), orthographic pixel scale, origin, horizontal and vertical view vectors, pose, resolution, anchor convention and handedness. Centering, pose and scale must be fixed before comparing candidates.

- In OpenCV, isolate foreground with known alpha or an image-specific threshold and morphological cleanup. Verify the mask visually; white markings, holes, overlapping parts and antialiasing can break brightness-based segmentation. Do not infer geometry from background removal alone.
- Record semantic part outlines or explicit masks, named landmarks, and uncertainty. Manually verify auto-segmentation, especially where ears/hair/limbs overlap. Mark visible-only observation, symmetry-based inference and hidden-side estimates separately.
- Use part masks or bounding rectangles consistently across candidates. A rectangle cropped from the whole foreground is a **local silhouette ROI**, not an independently segmented part. A color-threshold pigment region is a **painted-feature proxy**, not proof of 3D eye/nose/mouth geometry.
- In an orthographic coordinate convention with the model's front in -Y and height +Z, projection is u = cx + s(ex·p), v = cy - s(ez·p), where e_x is the camera's horizontal axis, e_z its vertical axis, and s pixels per design unit. Use the appropriate camera extrinsics for other views; don't recover metric depth from one projection or place the same silhouette on every side. For perspective, use calibrated projection and clip/depth tests instead.

## 2. Fit continuous volume before paint

Use procedural C++ where appropriate. For rounded bodies or heads, measure cross-section width of the assigned mask at successive heights; separate overlapping ornaments first. With a reliable symmetric reference, measure one contour and mirror only the intended symmetric geometry. For another subject use its natural cross-section axis or explicit 3D landmarks instead.

- For organic sections let rx(z) describe measured half-width, ry(z) the estimated depth half-width, cy(z) the section center. A useful implicit field is
  F = (sqrt((x/rx)^2 + ((y-cy)/ry)^2) - 1) * min(rx,ry).
  Its zero contour describes a section ellipse; this is distance-like, not an exact signed distance. Require strictly positive radii inside the modeled range, sensible cap closure, and test the profile from oblique angles. Do not automatically equate the two radii. Fit observed depth from a calibrated oblique/profile if available; otherwise keep a plausible depth hypothesis explicit.
- Keep both raw and smoothed half-width profiles. Clamp raw deviations against a median filter, smooth the base (Gaussian filter, spline or Bézier as appropriate), then restore small observed tufts only near the lateral silhouette. For example rx = r_smooth + (r_raw-r_smooth) * smoothstep(a,b,abs(x)/r_smooth). a,b are **design parameters**, with 0<a<b<=1 and positive nonzero minimum radius; check all section directions. The radial gate prevents every tiny row-level deviation becoming a ring around the volume. Use local Bézier guides or separate 3D hair clumps if the original has directional tufts rather than radial noise.
- Join body, limb and ear volumes with a suitable smooth-union implicit field, or build continuous mesh patches with deliberate topology. A tapered capsule or Bézier centerline + changing radius works for a curved appendage. Distinct rigid parts, shells and hinges need explicit mechanical seams, not organic welding.
- Record sample grid spacing, extent, blend width and units. Refine discretization only when the outline or feature detail needs it; a dense grid may create extremely short edges or sliver triangles. Cache crossing vertices to avoid unintentional cracks. Recalculate and verify normals, orientation, connected components, boundary/nonmanifold incidence, area distribution and intersections. One closed connected skin is not an animation-ready topology.
- Put the eye surface, nose, raised markings or hardware on actual local curved geometry when it needs independent depth or motion. Never make the reference art itself opaque to fake silhouette. Compare a neutral/clay render and explicit geometry alpha separate from the appearance render.

## 3. Map authored color to actual surface

For each new mesh vertex or UV texel p, compute its projection in each authorized reference; sample RGB only in the corresponding part's visible region. Convert the source's sRGB color into linear RGB before blending and storing linear vertex color; when using textures follow the texture's declared color space. Keep editable reference projection parameters and original image hashes.

A safer general map uses per-part, per-view weights, for example:

w_i(p) = confidence_i * visibility_i(p) * part_match_i(p) * max(0,n·v_i)^gamma

where n is outward surface normal, v_i faces the camera and visibility checks projected depth against a z-buffer/mesh ID, image bounds, and observed mask. Normalize the positive weights; blend towards a documented procedural/albedo fallback when observations are weak. In a single-view or uncalibrated illustration, use explicit region/direction gates only as a **heuristic** and mark the invisible areas inferred. Normal/depth visibility checks above are recommended for general calibrated mapping; they are not evidence that an existing heuristic implementation already uses ray tests.

- At the boundary, use a small, bounded, part-local extrapolation from valid foreground color to prevent white-background seams. Never fill hidden backs with arbitrary nearest facial pixels or copy eye/nostril shapes onto occluded cheeks. Restrict every extrapolated sample by semantic part, source confidence and distance to observed foreground.
- Separate features from coat/material maps. If a side view contains eyes, mouth or labels already modeled independently, mask them out of the coat-only map. If inpainting is used, keep an untouched input and mark the replacement color inferred, not observed. Avoid painting a second face on the far side.
- For a tail, tube or similarly curved colored feature, use its own normalized centerline/arclength/radial coordinates for the unobserved side and a controlled visible-view transition. Never accept colors sampled from a different overlapping part. A designed procedural band on the hidden side is preferable to an unobserved photo claim.
- Vertex colors are suitable for broad stylized patterns; use UV texture or another representation where required by resolution and topology. Compare the artifact at the intended size: high vertex count alone does not guarantee accurate detail. If mapping is lost during simplification or retopology, reproject approved color and revalidate.
- A source illustration may include baked light/shadow/glints. If reproducing that fixed rendered look, unlit color may be appropriate. If real-time relighting is required, estimate albedo separately, avoid double-baked highlights, select a lit shader and evaluate with multiple light directions. Do not assume unlit is the same as a complete cel shading system.

## 4. Treat shape, color and shader as independent hypotheses

Use checkpoint A/B with the approved camera/pose/resolution. Changing both geometry and color can be necessary when the surface shifts, but mark the compound change; do not claim the individual contribution without controlled ablation.

| Pass | What changes | Acceptance evidence |
|---|---|---|
| A baseline | No changes; preserve source and previous model | Matched image, opaque geometry mask, appearance render, metrics |
| B measured shape | Section widths, part junctions, landmarks and side depth | Neutral front/side/oblique geometry, per-part boundary and landmark scores |
| C local smoothing | Seams, bevels, contour detail only where supported | Close-ups, wireframe, curvature/continuity, unchanged approved regions |
| D appearance map | Color projection, feature masks, side fallback and shader independently when possible | Identical geometry/pose, overlap color, explicit feature mask, side/back inspection |
| E refine residuals | Small prioritized geometry corrections; recalibrate mapped color if necessary | Geometry improves; disclose paint regression/newly visible pixels, compare against A and best checkpoint |
| F export and motion | Actual artifact reload, runtime materials, rig checks | Color/shape parity, source/asset hashes, motion and deformation gates |

Keep the best **valid** checkpoint. Reject or retain separately any candidate that fits the front better but loses higher-priority side geometry, identity, topology, required motion or visible material. If the only change is color, the opaque geometry mask should remain constant. If only shape changes, overlap-color means can still change because the visible pixel set changes: examine coverage, shared exact pixels and local overlays; never optimize color by removing hard-to-match geometry.

## 5. Numeric QA and CLI

The reusable [reference_mapping_metrics.py](../scripts/reference_mapping_metrics.py) measures locked images with explicit foreground. Requires Python, Pillow, NumPy and OpenCV. Pin and record the tested versions in the job workspace. It neither guesses semantic regions nor moves the camera. For silhouette-only alpha tests, retain [ortho_silhouette_compare.py](ortho-silhouette-qa.md).

```sh
# Reference art RGB needs an explicit verified mask (L/1 grayscale, same dimensions).
# Candidate image is an actual neutral/appearance render with geometry alpha.
python scripts/reference_mapping_metrics.py reference.png render-front.png \
  --reference-mask reference-mask.png --regions semantic.json --output front-qa.json
# Repeat with the same camera baseline; run again separately for each other view.
python scripts/reference_mapping_metrics.py previous.png candidate.png --output reload-qa.json
python -m unittest discover -s tests -p test_reference_mapping_metrics.py
```

Example config (all bounds and points have to be replaced per subject; boxes are half-open):

```json
{
  "regions": [
    {"name": "feature_roi", "box_xyxy": [20, 20, 100, 150]},
    {"name": "separate_part", "reference_mask": "part-art.png", "candidate_mask": "part-render.png"}
  ],
  "landmarks": {
    "visible_anchor": {"reference": [42, 78], "candidate": [43, 81]}
  }
}
```

Report intersection-over-union on the explicit masks, reference-only/candidate-only and overlap counts, reference coverage, symmetric boundary sample mean/p95 in pixels, and named landmark residuals. The CLI computes Delta E 1976 as Euclidean Lab difference of foreground-overlap RGB (OpenCV float Lab, normalized RGB, raw straight RGB within the alpha threshold). It reports null for unavailable overlap and for empty boundaries. This is not color fidelity outside the intersection. If another pipeline composites semi-transparent edges against a background before conversion, keep that measurement convention separate; do not compare rounded numbers as if identical. For local ROI boundary distance, crop boundaries are included, so use the same ROI and treat the number as a diagnostic only. Color masks/part thresholds must be defined and validated for the actual artwork; a failed threshold is not necessarily a failed geometric part.

For a general improvement loop, project actual vertices or render the subject's mesh ID / depth / normal buffers, color the overlay of missing vs excess masks, and use those differences to choose one parameter group for the next pass. This CLI's seven regression tests check unchanged images, separate shape-only/color-only changes, zero overlap, part masks, landmarks and invalid inputs. It is a useful inspection tool, not a generalized automatic 3D generation backend.

## 6. Validate the exported artifact and topology

A look in the editor is not the delivery: export, re-import the actual file independently, render the same reference view and compare. Use a target runtime load and official validator when available. For glTF vertex color confirm the intended accessor is `COLOR_0` and color values are linear multipliers of base color. `KHR_materials_unlit` is an appropriate alternative to lit PBR for explicit unlit designs, not an automatic repair for all materials. If the exporter writes the intended colors into an alternative attribute, first inspect actual accessor values and intended material; make a minimal targeted correction only when justified. Never blindly replace all materials of a mixed-material model or discard other color attributes. Preserve the BIN buffer, nodes, indices, accessors, skin, weights, animations and extension declarations, verify file structure and hash, and compare an independent reload. For see-through parts, use opaque geometry-ID alpha for silhouette and retain actual transparency for the separate appearance test.

- Verify continuous skin or deliberate seams, manifold incidence, winding/normals, near-zero triangle area, aspect ratio, mesh/weight invariants. Manifold edge incidence alone does not prove the absence of self-intersections or degenerate faces.
- For organic motion, inspect shoulder/knee/hip/paw/neck/tail at rest and bent poses. Measure normalized skin weights, edge-length strain ratios (exclude tiny edges with a recorded threshold), ground penetration, stance foot drift and attachment clearance over required frames. Distinguish a rotating camera from an actual turning animation. A successful foot-height check alone does not prove fluid motion, absence of foot sliding, or qualified topology.
- If retopology fails or creates worse deformations, preserve the visual checkpoint while building a separate low-poly/quad candidate with explicit deformation loops and reprojected colors. Never rename triangulated implicit skin as an edge-loop-optimized mesh. Follow the [quality guide](quality.md) and the relevant human/animal/robot/object motion route.

References: [glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html), [KHR_materials_unlit official extension](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_unlit/README.md). This workflow keeps asset-specific measurements, reference art and build histories private.
