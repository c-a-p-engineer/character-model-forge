"""Summarize paired signed depth gaps in matched motion captures."""
from math import isfinite
from numbers import Real


def compare_gaps(baseline, candidate, tolerance=0.0):
    """Compare signed depth gaps sampled at identical (frame, point) pairs.

    Negative means behind the sampled substrate. None means no intersection
    and is reported as missing coverage, not treated as clearance.
    """
    if not isinstance(tolerance, Real) or not isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and nonnegative")
    if not baseline or len(baseline) != len(candidate) or not baseline[0]:
        raise ValueError("expected nonempty matched frame x point grids")
    points = len(baseline[0])
    minimum = [None, None]
    misses = [0, 0]
    new_misses = []
    penetrations = [0, 0]
    new_penetrations = []
    paired = 0
    for f, (ar, br) in enumerate(zip(baseline, candidate)):
        if len(ar) != points or len(br) != points:
            raise ValueError("point count changes between captures")
        for p, (a, b) in enumerate(zip(ar, br)):
            for j, gap in enumerate((a, b)):
                if gap is None:
                    misses[j] += 1
                elif isinstance(gap, bool) or not isinstance(gap, Real) or not isfinite(gap):
                    raise ValueError("sign gaps must be finite numbers or None")
                else:
                    minimum[j] = gap if minimum[j] is None else min(minimum[j], gap)
                    penetrations[j] += gap < -tolerance
            if a is not None and b is None:
                new_misses.append((f, p))
            if a is not None and b is not None:
                paired += 1
                if a >= -tolerance and b < -tolerance:
                    new_penetrations.append((f, p))
    return dict(frames=len(baseline), points=points, paired=paired, minimum=minimum,
                misses=misses, penetrations=penetrations, new_misses=new_misses,
                new_penetrations=new_penetrations)
