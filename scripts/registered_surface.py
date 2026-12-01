"""Evaluate registered UV points on an indexed surface in its local coordinate system."""
import numpy as np


def surface_points(positions, uv, triangles, queries, *, tolerance=1e-7):
    """Return triangle-interpolated positions. Reject missing or ambiguous UV charts.

    Overlaps that resolve to the same point, such as shared triangle edges, are valid.
    Supply triangles from one intended island when the mesh uses stacked UVs.
    """
    positions, uv, queries = (np.asarray(a, dtype=float) for a in (positions, uv, queries))
    triangles = np.asarray(triangles)
    if positions.ndim != 2 or positions.shape[1] != 3 or uv.shape != (len(positions), 2):
        raise ValueError("Expected one (u, v) for every local XYZ position")
    if queries.ndim != 2 or queries.shape[1] != 2:
        raise ValueError("Expected UV queries of shape (n, 2)")
    if triangles.ndim != 2 or triangles.shape[1] != 3 or triangles.dtype.kind not in "iu":
        raise ValueError("Expected indexed triangles of shape (n, 3)")
    if np.any(triangles < 0) or np.any(triangles >= len(positions)):
        raise ValueError("Triangle index out of range")
    if tolerance <= 0 or not np.isfinite(tolerance) or not all(np.isfinite(x).all() for x in (uv, positions, queries)):
        raise ValueError("Expected finite input and a positive tolerance")
    chart = uv[triangles]
    a, b = chart[:, 1] - chart[:, 0], chart[:, 2] - chart[:, 0]
    def cross2(x, y):
        return x[:, 0] * y[:, 1] - x[:, 1] * y[:, 0]

    area = cross2(a, b)
    # Relative to cell size so a valid small island is not dropped.
    valid = np.abs(area) > np.finfo(float).eps * np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1)
    denominator = np.where(valid, area, 1.)
    result = np.empty((len(queries), 3))
    for i, query in enumerate(queries):
        offset = query - chart[:, 0]
        v, w = cross2(offset, b) / denominator, cross2(a, offset) / denominator
        weights = np.column_stack((1 - v - w, v, w))
        inside = valid & (weights.min(axis=1) >= -tolerance)
        if not np.any(inside):
            raise ValueError(f"UV query {i} falls outside the selected chart")
        hits = np.einsum("ij,ijk->ik", weights[inside], positions[triangles[inside]])
        if np.any(np.ptp(hits, axis=0) > tolerance):
            raise ValueError(f"UV query {i} maps to overlapping surfaces")
        result[i] = hits[0]
    return result
