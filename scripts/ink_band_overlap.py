"""Check for two distinct dark contours in aligned animation image crops."""
import numpy as np


def overlapping_band_columns(mask, min_band=2, min_gap=3, max_gap=30, margin=0):
    """Return columns with two separated vertical runs in a boolean ink mask.

    All thresholds are pixels at the input scale. Distinct real contours may
    also qualify: validate crop choice and interpret side by side with renders.
    """
    m = np.asarray(mask)
    if m.ndim != 2 or m.dtype != np.bool_ or not all(isinstance(x, int) for x in (min_band, min_gap, max_gap, margin)):
        raise ValueError("expected a two-dimensional boolean mask and integer pixel thresholds")
    if min_band < 1 or min_gap < 1 or max_gap < min_gap or margin < 0:
        raise ValueError("invalid pixel thresholds")
    columns = []
    for x in range(margin, m.shape[1] - margin):
        edges = np.flatnonzero(np.diff(np.r_[False, m[:, x], False]))
        bands = [(a, b) for a, b in zip(edges[::2], edges[1::2]) if b - a >= min_band]
        if any(min_gap <= c - b <= max_gap for (_, b), (c, _) in zip(bands, bands[1:])):
            columns.append(x)
    return columns
