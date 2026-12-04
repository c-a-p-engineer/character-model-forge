# Sampled motion clearance against a base surface

For a thin sprung layer near a surface, compare the fixed and animated variants under the same driving motion, fixed simulation step, and point indices. Work in the base part's local frame so the global turn is not counted as local motion. On each frame sample the deformed layer vertices; query the actual base triangles along the chosen projection and store signed distances. Record missing samples as `None` instead of assuming safe clearance. Keep intentional embedded roots separate from free-end samples. Measure an anchored root and rigid neighboring accessory as a separate check.

The dependency-free `compare_gaps` summarizes minima, coverage loss and newly penetrating frame-point pairs; the latter must not be inferred from aggregate counts alone. Set tolerance in your capture units. Orthographic depth sampling is not a continuous mesh collision test or a Euclidean nearest-surface distance. Render the poses and explicitly disclose unsampled regions, ranges and runtimes.

```sh
PYTHONPATH=scripts python -m unittest discover -s tests -p test_motion_clearance.py -v
```
