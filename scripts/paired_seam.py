"""Pair two equally sampled open mesh boundaries without welding UVs or materials."""
import numpy as np


def boundary_cycles(points, triangles, decimals=5):
    """Return ordered rings of unique positions plus the map for UV-split vertices.

    Ignore branched boundary components. A branch cannot be matched as a cycle.
    """
    vertices, inverse = np.unique(points.round(decimals), axis=0, return_inverse=True)
    faces = inverse[np.asarray(triangles, dtype=int).reshape(-1, 3)]
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    edges, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    neighbors = {}
    for a, b in edges[(counts == 1) & (edges[:, 0] != edges[:, 1])]:
        neighbors.setdefault(a, []).append(b)
        neighbors.setdefault(b, []).append(a)
    remaining = set(neighbors)
    rings = []
    while remaining:
        start = min(remaining)
        component = set()
        todo = [start]
        while todo:
            v = todo.pop()
            if v in component:
                continue
            component.add(v)
            todo.extend(neighbors[v])
        remaining.difference_update(component)
        if any(len(neighbors[v]) != 2 for v in component):
            continue
        ring = [start]
        previous, current = start, min(neighbors[start])
        while current != start:
            ring.append(current)
            forward = [v for v in neighbors[current] if v != previous]
            previous, current = current, forward[0]
        rings.append(np.asarray(ring))
    return vertices, inverse, rings


def align_cycle(moving, fixed):
    """Choose cyclic offset and orientation with smallest squared rest-space error."""
    if moving.shape != fixed.shape or moving.ndim != 2 or len(moving) < 3:
        raise ValueError("Expected two equally sampled boundary rings")
    candidates = (np.roll(sequence, shift, axis=0)
                  for sequence in (fixed, fixed[::-1]) for shift in range(len(fixed)))
    return min(candidates, key=lambda pts: float(np.square(pts - moving).sum()))
