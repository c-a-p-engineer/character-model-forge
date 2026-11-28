"""Topology-preserving head registration in Blender world axes (X, depth Y, Z)."""

from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class HeadFit:
    source_min: tuple
    source_max: tuple
    target_min: tuple
    target_max: tuple
    source_rows: tuple = ()
    target_rows: tuple = ()

    def __post_init__(self):
        for low, high in ((self.source_min, self.source_max), (self.target_min, self.target_max)):
            if len(low) != 3 or len(high) != 3 or any(
                not isfinite(a) or not isfinite(b) or b <= a for a, b in zip(low, high)
            ):
                raise ValueError("Head bounds must have three finite nonzero spans")
        if len(self.source_rows) != len(self.target_rows):
            raise ValueError("Source and target landmarks must correspond")
        for rows, low, high in (
            (self.source_rows, self.source_min[2], self.source_max[2]),
            (self.target_rows, self.target_min[2], self.target_max[2]),
        ):
            nodes = (low, *rows, high)
            if any(not isfinite(a) or b <= a for a, b in zip(nodes, nodes[1:])):
                raise ValueError("Landmarks must be ordered strictly between chin and crown")

    def __call__(self, point):
        x, depth, height = point
        sx, sy, sz = self.source_min
        tx, ty, tz = self.target_min
        width_scale = (self.target_max[0] - tx) / (self.source_max[0] - sx)
        # A front portrait supplies scale and front placement. Preserve the donor's
        # depth-to-width ratio unless the available envelope is shallower.
        depth_scale = min(width_scale, (self.target_max[1] - ty) / (self.source_max[1] - sy))
        source = (sz, *self.source_rows, self.source_max[2])
        target = (tz, *self.target_rows, self.target_max[2])
        return tx + (x - sx) * width_scale, ty + (depth - sy) * depth_scale, monotone_height(height, source, target)


def monotone_height(height, source, target):
    """Interpolate ordered landmarks with a monotonic cubic, linear outside the face."""
    slopes = tuple((b - a) / (d - c) for a, b, c, d in zip(target, target[1:], source, source[1:]))
    tangents = (slopes[0], *(2 * a * b / (a + b) for a, b in zip(slopes, slopes[1:])), slopes[-1])
    if height <= source[0]:
        return target[0] + (height - source[0]) * tangents[0]
    if height >= source[-1]:
        return target[-1] + (height - source[-1]) * tangents[-1]
    i = bisect_right(source, height) - 1
    span = source[i + 1] - source[i]
    u = (height - source[i]) / span
    delta = target[i + 1] - target[i]
    return target[i] + u * (
        span * tangents[i] + u * (3 * delta - span * (2 * tangents[i] + tangents[i + 1])
        + u * (-2 * delta + span * (tangents[i] + tangents[i + 1])))
    )
