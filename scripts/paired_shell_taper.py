"""Taper an inner shell vertex toward its explicit outer match."""
from math import dist, isfinite


def taper_inner(outer, inner, amount, minimum_gap):
    """Return a new inner position on the original pair segment.

    Keep the outer position and pairing. amount is in [0, 1]. The minimum
    applies to the actual Euclidean pair distance, not the whole mesh.
    """
    if len(outer) != 3 or len(inner) != 3 or not all(isfinite(x) for x in (*outer, *inner, amount, minimum_gap)):
        raise ValueError("expected finite 3D positions and taper parameters")
    if not 0 <= amount <= 1 or minimum_gap <= 0:
        raise ValueError("expected taper in [0, 1] and a positive gap")
    gap = dist(outer, inner)
    if gap < minimum_gap:
        raise ValueError("existing gap is smaller than the requested minimum")
    retain = max(1-amount, minimum_gap/gap)
    if retain == 1:
        return tuple(inner)
    return tuple(o+retain*(i-o) for o,i in zip(outer,inner))
