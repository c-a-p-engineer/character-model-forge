"""Experimental CPU implicit-surface probe; no rig or VRM export."""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import trimesh
from skimage.measure import marching_cubes

# Original synthetic mascot, Z up, front -Y. Ellipsoid fields are approximate SDFs.
PARTS = [((0, 0, 0.70), (0.54, 0.40, 0.57)),
         ((0, -0.04, 1.40), (0.69, 0.48, 0.56)),
         *(( (s * 0.45, 0, 1.86), (0.19, 0.24, 0.38)) for s in (-1, 1)),
         *(( (s * 0.52, 0, 0.80), (0.25, 0.24, 0.34)) for s in (-1, 1)),
         *(( (s * 0.26, -0.12, 0.23), (0.26, 0.30, 0.23)) for s in (-1, 1))]
BOUNDS = ((-1.05, 1.05), (-0.85, 0.85), (-0.20, 2.45))


def smooth_min(a, b, k):
    if k == 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - k * h * h / 4


def build(n, blend):
    if not 24 <= n <= 160 or not 0 <= blend <= 0.18:
        raise ValueError('resolution 24..160, blend 0..0.18')
    axes = [np.linspace(lo, hi, n, dtype=np.float32) for lo, hi in BOUNDS]
    xyz = np.meshgrid(*axes, indexing='ij', sparse=True)
    field = None
    for center, radii in PARTS:
        d = (np.sqrt(sum(((v-c)/r)**2 for v,c,r in zip(xyz,center,radii))) - 1) * min(radii)
        field = d if field is None else smooth_min(field, d, blend)
    if any(np.min(np.take(field, i, axis=a)) <= 0 for a in range(3) for i in (0, -1)):
        raise ValueError('surface touches sampling boundary')
    v, f, _, _ = marching_cubes(field, 0, spacing=tuple(float(x[1]-x[0]) for x in axes),
                                allow_degenerate=False)
    v += np.array([x[0] for x in axes])
    mesh = trimesh.Trimesh(vertices=v, faces=f, process=False)
    if mesh.volume < 0:
        mesh.invert()
    if not (mesh.is_watertight and mesh.is_winding_consistent and mesh.volume > 0
            and len(mesh.split(only_watertight=False)) == 1):
        raise ValueError('invalid or disconnected shell')
    return mesh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    report = {}
    for name, n, blend in [('hard', 96, 0), ('coarse', 48, 0.12), ('smooth', 96, 0.12)]:
        t = time.perf_counter()
        mesh = build(n, blend)
        path = args.output / (name + '.glb')
        mesh.export(path)
        loaded = trimesh.load(path, force='mesh', process=False)
        if not (loaded.is_watertight and loaded.is_winding_consistent and loaded.volume > 0
                and len(loaded.split(only_watertight=False)) == 1):
            raise ValueError('invalid exported mesh')
        report[name] = dict(grid=n, blend=blend, vertices=len(loaded.vertices),
                            faces=len(loaded.faces), volume=float(loaded.volume),
                            watertight=True, components=1,
                            seconds=round(time.perf_counter()-t, 3))
    (args.output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
