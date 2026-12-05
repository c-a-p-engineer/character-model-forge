# Tapering a paired moving edge (experimental)

For an already paired closed shell whose lower lip reads as a horizontal
band, keep the outer layer fixed and move inner vertices toward their
corresponding partners along the pair vectors. Smooth the amount toward zero
in both longitudinal and circumferential directions. Inspect a neutral
material first. If the silhouette is not meant to change, the outer vertex
coordinates stay identical. Recompute normals of affected faces/vertices and
keep the rim connector rather than cutting a hole.

`scripts/paired_shell_taper.py` defines the point-wise operation, with a
positive minimum rest gap. `scripts/paired_shell_weights.py` validates the
shared influence prerequisite, which permits identical affine skin transforms
for each pair with linear blend skinning. The ratio along the pair segment is
then preserved under those transforms, **not** the absolute thickness in all
poses. The point-wise rule does not guarantee positive volume or rule out
neighboring face intersections; check face orientation, topology, both wall
surfaces, and the animated rim against nearby geometry. Inspect side and rear
from below where inner edges become visible. Do not use this for independently
skinned layers without accounting for the differing transforms.

```sh
PYTHONPATH=scripts python -m unittest discover -s tests -p 'test_paired_shell_taper.py' -v
```
