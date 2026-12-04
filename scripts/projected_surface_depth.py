"""Frontmost depth on tessellated surfaces in an orthographic camera frame."""
import numpy as np


class ProjectedSurfaceDepth:
    """Query triangles in (image_x, image_y, camera_depth), smaller depth nearer."""
    def __init__(self, triangles):
        t = np.asarray(triangles, dtype=float)
        if t.ndim != 3 or t.shape[1:] != (3, 3) or not np.isfinite(t).all():
            raise ValueError("expected finite triangles of shape (n, 3, 3)")
        o, b, c = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        det = b[:, 0] * c[:, 1] - c[:, 0] * b[:, 1]
        area_scale = np.linalg.norm(b[:, :2], axis=1) * np.linalg.norm(c[:, :2], axis=1)
        ok = np.abs(det) > 32 * np.finfo(float).eps * area_scale
        if not np.any(ok):
            raise ValueError("no nondegenerate projected triangles")
        self.o, self.b, self.c, self.det = o[ok], b[ok], c[ok], det[ok]

    def front(self, x, y):
        """Return interpolated depth; miss is None, not a made-up surface."""
        if not np.isfinite([x, y]).all():
            raise ValueError("query coordinates must be finite")
        o, b, c = self.o, self.b, self.c
        dx, dy = x - o[:, 0], y - o[:, 1]
        u = (dx * c[:, 1] - c[:, 0] * dy) / self.det
        v = (b[:, 0] * dy - dx * b[:, 1]) / self.det
        eps = 1.e-9
        hit = (u >= -eps) & (v >= -eps) & (u + v <= 1 + eps)
        if not np.any(hit):
            return None
        return float(np.min((o[:, 2] + u * b[:, 2] + v * c[:, 2])[hit]))
