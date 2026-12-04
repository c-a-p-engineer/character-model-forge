"""Assign two-neighbor glTF weights along a normalized strand parameter."""
from bisect import bisect_right
from math import isfinite


def chain_skin(t, stations, joint_indices, slots=4):
    """Return padded joint indices and weights for one strand ring.

    Stations must strictly increase from zero to one. The indices refer to the
    skin's joints array, not necessarily the glTF node indices. Empty slots use
    index zero and weight zero, so they cannot refer to an inactive joint.
    """
    if (
        len(stations) != len(joint_indices)
        or len(stations) < 2
        or not 2 <= slots <= 4
        or not isfinite(t)
        or not 0 <= t <= 1
        or stations[0] != 0
        or stations[-1] != 1
        or any(not isfinite(x) for x in stations)
        or any(a >= b for a, b in zip(stations, stations[1:]))
        or any(not isinstance(j, int) or j < 0 for j in joint_indices)
    ):
        raise ValueError("invalid chain stations, joints, or sample")
    i = min(len(stations) - 2, bisect_right(stations, t) - 1)
    f = (t - stations[i]) / (stations[i + 1] - stations[i])
    rows = [(j, w) for j, w in zip(joint_indices[i:i+2], (1-f, f)) if w > 0]
    pad = slots - len(rows)
    return [j for j, _ in rows] + [0] * pad, [w for _, w in rows] + [0.] * pad
