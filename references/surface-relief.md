# Surface-seated relief for stylized hair (experimental)

Where overlapping clump meshes leave an unintended crease where they emerge
from the crown, sculpt the rooted portion into the existing closed shell.
An independent capped piece is still preferable for a visibly free tip or
a piece that must move independently. Do not use a color-only seam to hide
a structural intersection.

1. Use the existing mesh's circumferential sections or its own UVs, not
   mismatched reference-view projections. Set a few sparse guides and vary
   their lengths, widths and turn directions. Work outward, with a bounded
   local displacement, so the inner lining remains available as a separate
   clearance reference.
2. For each point, wrap its offset around the section if it is periodic,
   then call `relief_band`. Ease the band's height in along the guide and
   taper its width toward the end. The cross-section reaches zero height
   and zero slope at each edge. For overlaps, use `blend_relief`: its height
   lies between the highest band and the sum. Cap the result for the mesh.
3. Rebuild unit normals, preserve inner/outer rim connectivity, and verify
   that there are two oppositely oriented incident faces on every closed
   edge, positive signed volume and no degeneracies. These checks alone
   do not detect all self-intersections or confirm appropriate styling.
4. Compare under a glancing, neutral-material sweep over side, rear and
   raised/lowered camera angles. Also view the intended material. Reject a
   sample with inflated rounded ridges, rows of evenly spaced grooves,
   degraded silhouette, or insufficient tessellation. Test collision and
   weights separately when adding movement.

The helper is backend-independent and contains no mesh, character parameters,
external dependencies, or rendering claims. Synthetic tests cover edge slope,
asymmetry, blend limits, and seam periodicity.

```sh
PYTHONPATH=scripts python -m unittest discover -s tests -p 'test_surface_relief.py' -v
```
