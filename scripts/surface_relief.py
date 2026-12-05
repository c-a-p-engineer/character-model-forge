"""Compact nonnegative relief fields for an existing closed surface."""
from math import isfinite


def relief_band(offset, left_width, right_width, amplitude, exponent=2.0):
    """Return an outward displacement; the band edge has a zero slope.

    Offsets and widths must use the same coordinate units. On a periodic
    surface wrap offsets to the shortest signed arc before calling this.
    Widths and amplitude can vary smoothly along the longitudinal guide.
    """
    if not all(map(isfinite, (offset, left_width, right_width, amplitude, exponent))):
        raise ValueError("relief inputs must be finite")
    if min(left_width, right_width) <= 0 or amplitude < 0 or exponent <= 1:
        raise ValueError("positive widths, nonnegative height and exponent > 1 required")
    d = offset / (right_width if offset >= 0 else left_width)
    return amplitude * max(0.0, 1.0-d*d)**exponent


def blend_relief(heights, power=5.0):
    """Soft max of overlapping outward bands, without additive double ridges."""
    h = tuple(heights)
    if not isfinite(power) or power <= 1 or any(not isfinite(x) or x < 0 for x in h):
        raise ValueError("nonnegative finite heights and finite power > 1 required")
    peak = max(h, default=0.0)
    if peak == 0.0:
        return 0.0
    return peak * sum((value/peak)**power for value in h)**(1/power)
