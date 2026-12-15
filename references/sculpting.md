# Experimental implicit sculpting (CPU)

## Scope and method

This optional geometry probe evaluates a coarse-to-fine implicit-surface workflow before rigging. Use it when an organic shell (mascot, toy, stylized head blockout) benefits from integrated transitions instead of intersecting primitives. Do not replace the existing PNG, Paper VRM, or rigid Forma routes. This is not Blender Voxel Remesh, an automatic image-to-3D system, or a VRM generator.

1. Establish independent semantic volumes and proportion landmarks. Keep parts that must retain separate material, articulation or topology (eyes, teeth, garments, hair locks, accessories) separate from the skin/shell field.
2. Compose an approximate signed field from ellipsoids, with hard minimum as a control and polynomial smooth minimum for localized joining. A scaled ellipsoid field is not an exact Euclidean SDF; smooth-min also expands volume. Compare blend strength against silhouette and attachment landmarks; do not assume more blending is better.
3. Sample a bounded coarse grid, inspect the clay blockout, then increase resolution after major shape decisions. Extract the zero isosurface with Lewiner marching cubes. Keep the coarse and hard-union controls.
4. Validate the actual exported mesh after reload: one connected shell, closed edges, consistent winding and positive volume. Compare fixed orthographic front, oblique and profile views. These gates do not prove absence of all self-intersections or suitability for animation.
5. Before production: retopologize with intentional deformation loops, establish UVs/materials and normals, then rig, weight, build expression morphs and validate in the delivery viewer. Do not remesh an already accepted skinned or morph-enabled mesh without an explicit transfer/revalidation plan. Use the existing [VRM workflow](vrm-workflow.md), [silhouette QA](ortho-silhouette-qa.md) and subject guides.

For a human head, limit implicit blending to the blockout of skull, jaw, cheek, nose and neck. Preserve separate eyeballs, eyelid/lip topology, hair and asymmetric identity features; use the [human guide](vrm-human.md). Human-head fidelity, surface fitting, retopology, expressions, C++ and Blender comparisons remain unverified.

## Reproduction

Tested in a ChatGPT Linux CPU sandbox, Python 3.13.5, NumPy 2.3.5, scikit-image 0.26.0, trimesh 4.11.1, Pillow 12.3.0. These are optional direct dependency versions, not a complete transitive lock. Existing baseline requirements are unchanged. In a separate virtual environment with reviewed packages:

```sh
python -m pip install numpy==2.3.5 scikit-image==0.26.0 trimesh==4.11.1 Pillow==12.3.0
python scripts/sculpt_probe.py output/sculpt-probe
python scripts/render_sculpt_probe.py output/sculpt-probe
PYTHONPATH=scripts python -m unittest discover -s tests -p 'test_sculpt_probe.py' -v
```

A new output directory is required. Outputs are hard.glb, coarse.glb, smooth.glb, report.json and comparison.png. The fixture is an original synthetic seven-volume mascot encoded in the script; no input image or third-party asset is used. Coordinates are probe-local Z-up, front -Y; the raw GLB is not a production Y-up rig. The CPU comparison is a face-shaded depth-sorted painter preview, not a full z-buffer renderer or independent VRM viewer. Do not commit reproducible mesh and render outputs.

## Observed result (2026-12-15)

| Candidate | Grid | Blend | Vertices | Triangles | Volume | Build/export/reload (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hard union | 96 | 0 | 23432 | 46860 | 1.460878 | 0.246 |
| Coarse smooth | 48 | 0.12 | 5474 | 10944 | 1.508065 | 0.058 |
| Fine smooth | 96 | 0.12 | 22242 | 44480 | 1.511522 | 0.240 |

All three actual exported GLBs reloaded with a single connected watertight shell, consistent winding and positive volume. Three targeted unit tests passed (union formula, geometry/roundtrip, parameter rejection). Visual inspection of the nine clay renders showed smoother ear/head, neck, arm and foot joins in the fine smooth candidate; the coarse candidate has visible facets. The fine candidate's volume increased about 3.47% over the hard control, so use blending selectively. These timings are single-run observations, not a cross-language performance benchmark.

The probe is verified only for this static fixture in the above environment. No facial detail, image alignment, rig, motion, VRM export, Codex Cloud reproduction or full repository regression was executed. No Blender installation was available. Optional dependency installation in a clean environment and transitive supply-chain/advisory review remain open before promoting this path to a default.

## Sources and dependencies

- Research lead: [X post](https://x.com/semichenkko/status/2125607927939551327). Direct retrieval failed; the original author's exact procedure was not reproduced or imported. This probe implements general implicit modeling principles independently.
- [Smooth minimum — Inigo Quilez](https://iquilezles.org/articles/smin/) (mathematical method, no third-party source imported).
- [Blender remeshing manual](https://docs.blender.org/manual/en/5.4/modeling/meshes/retopology.html) (contrast with this field-based probe; voxel topology is not animation topology).
- [scikit-image marching cubes API](https://scikit-image.org/docs/stable/api/skimage.measure.html#skimage.measure.marching_cubes), [license](https://scikit-image.org/docs/stable/license.html) (BSD-3-Clause with component notices).
- [NumPy source and license](https://github.com/numpy/numpy/blob/main/LICENSE.txt) (BSD-3-Clause with component notices).
- [trimesh](https://pypi.org/project/trimesh/) (MIT); [Pillow](https://github.com/python-pillow/Pillow) (MIT-CMU).
- These established projects have documented APIs and published releases; no new package was downloaded or installed in this run. No bundled binaries, source, weights or third-party assets are added. Review current advisories and transitive notices before adoption or redistribution.
