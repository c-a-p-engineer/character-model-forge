# Depth alignment for independently layered geometry

Align an upper patch to the **actual triangles of its base mesh**, not to an analytic surface used before tessellation. Small discrepancies can cause a lifted patch to disappear and reappear at a grazing angle.

`scripts/projected_surface_depth.py` takes orthographic camera-space triangles as `(image_x, image_y, camera_depth)`. `ProjectedSurfaceDepth(triangles).front(x, y)` interpolates the nearest plane; smaller depth is nearer. No hit is returned as `None`. Use the same units, camera and mesh LOD for the query and resulting layer, then apply attachment penetration and lift deliberately. If the projected query misses, revise the patch boundary or handle it explicitly rather than extrapolating. Both triangle windings count, so segment the intended substrate first.

Compare the original textured view, diagnostic material colors, and a render with the independent layer hidden. Use matched frontal, oblique and profile views and inspect the roots and tip. A correct static query guarantees neither a clearance after deformation nor complete decoupling from copied paint. Recheck in the runtime used for delivery. NumPy is optional; this helper does not change any baseline or provide perspective, collision detection, BVH acceleration or a hair backend.

```sh
PYTHONPATH=scripts python -m unittest discover -s tests -p test_projected_surface_depth.py -v
```
