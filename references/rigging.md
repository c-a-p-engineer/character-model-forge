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
