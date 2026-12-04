"""Measure runtime sole samples over an expected stance interval."""
from math import isfinite


def measure_contact(samples, *, period, onset, stance, end_margin=0.04, ground_vz=0.0):
    """Return sole height extrema and fore/aft spread relative to the ground.

    Each sample is (seconds, lowest sole Y in m, mean sole Z in m)
    at a unique time in [0, period). Supply samples from evaluated skinned
    vertices for one anatomical foot, after any retargeting. The stance
    starts at normalized phase 'onset', which can wrap past the loop seam.
    'ground_vz' is signed (negative for a backwards moving treadmill).
    """
    if not (
        all(map(isfinite, (period, onset, stance, end_margin, ground_vz)))
        and period > 0
        and 0 <= onset < 1
        and 0 <= 2 * end_margin < stance <= 1
    ):
        raise ValueError("invalid contact interval")
    heights, z_aligned, seen = [], [], set()
    for timestamp, sole_y, sole_z in samples:
        if (
            not all(map(isfinite, (timestamp, sole_y, sole_z)))
            or not 0 <= timestamp < period
            or timestamp in seen
        ):
            raise ValueError("expected finite samples with unique cycle times")
        seen.add(timestamp)
        delta = (timestamp / period - onset) % 1
        if end_margin < delta < stance - end_margin:
            heights.append(sole_y)
            z_aligned.append(sole_z - ground_vz * period * delta)
    if len(heights) < 2:
        raise ValueError("too few samples inside the stance interval")
    return {
        "measured_samples": len(heights),
        "sole_min_y_m": min(heights),
        "sole_max_y_m": max(heights),
        "fore_aft_spread_m": max(z_aligned) - min(z_aligned),
    }
