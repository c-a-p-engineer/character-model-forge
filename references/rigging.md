# Guide coordinates and editable output

The guide belongs beside the immutable PNG. The build verifies its Git blob identity before reading it. Use `git hash-object picture.png` to obtain the blob identifier without writing an object. Guides are per illustration. The renderer and evaluation remain independent of the character design.

- `coordinates` defines the width and height of the drawing coordinate space for authoring. The builder scales points to the input PNG's native pixels. Origin is the upper left and positive Y goes down.
- List the base part first. Each child follows its parent. `pivot` is an absolute rest-pose point, measured at the joint rather than the center of the crop. Positive angles rotate clockwise. Parent transforms carry pivots along a chain.
- Child polygons claim source alpha in reverse guide order. Pixels claimed by a child are removed from the remaining source mask. The base receives the residual. Trace between separated silhouettes to prevent the parts from claiming stray pixels. At shared edges follow the outline of the nearer piece.
- Each part becomes a cropped RGBA PNG with its original visible pixels, plus an origin, pivot, parent and back-to-front `z` rank in [rig-v1.schema.json](../schemas/rig-v1.schema.json). Moving a part carries its descendants.
- A joint may specify an elliptical underpaint radius, the coordinate of an opaque nearby source-color sample and a probe radius. The cap is exported separately and marked inferred. Draw it behind the visible pose, with progressive coverage as the joint bends.
- Keep a bare neutral pose first. Include independent head and limb stress cases that match the intended use, then face states. Use blink masks that cover the eye ink while avoiding nearby foreground hair. Feather the patch boundary and inspect the enlarged face. Use an open mouth shape as a separate face overlay.
- Preserve the source asset and keep results in new directories. Production use of new sources requires their own confirmed asset rights.

See the complete [4-head guide](../examples/fixtures/blonde-red-eyes/rig-4heads.json) for 14 parts, five motion segments, and the shape and translation conventions.

## When a cutout is no longer enough

Use independently drawn or generated parts for deformable full-body rigs when the intended range exposes areas missing in the input. The guided CLI above does not generate these parts or solve true mesh deformation. Keep a cutout as the visual baseline, not as proof that the full rig works.

1. Register every part to the same neutral canvas before rigging. Compare a neutral reassembly to the reference with an overlay: align the head and body, then check the eyes, shoulders, wrist and ankle positions, garment hems and shoe sizes. Keep the neutral origin plus each part's crop offset. Do not scale parts individually to conceal mismatches between generated sheets.
2. Draw hidden surfaces that will become visible. Keep hair, brows, sclera, iris, eyelids, mouth, limbs and garments independent where the motion requires it. For a crossing layer, split the occluder instead of pinning the limb to one side of it: rear sleeve → upper arm → front sleeve; rear leg opening → leg → front hem; sole or rear strap → foot → front strap, as the design calls for. Include the concealed shoulder and underarm. Keep a separate shirt print attached to the same garment deformation, not to the chest or screen.
3. Anchor the limb at the anatomical joint and an animated hair lock at its root. Let its tip lag and settle. Parent hair accessories to their owning lock or head surface; keep the torso and shoulders independent of the head. For a slight head turn, coordinate features, the contour and hair parallax; do not scale the whole face or resize the iris for a blink. Keep eyebrow expression separate from gaze.
4. Check hair alpha over light and dark backgrounds and at the final output size. Distinguish an intended fine highlight from a matte fringe: semi-transparent edge pixels can still carry the backdrop color. Fix the edge without stripping intentional strands.
5. Decode the delivery clip and inspect both extremes and in-between frames: arm down → hand by head → down; step and knee bend; gaze plus blink; speaking; hair and accessory follow-through. Require stable shoulders during head motion, no duplicate source features or exposed holes, and preservation of the neutral design. Label the supported turn range and any manually inferred artwork.
