"""Monotone rest-space landmarks for a rigid-part rig.

Use normalized, measured landmarks, then apply the same map in one
common coordinate space to bind bones, base vertices and absolute morph
positions before export. Apply to positions, not bone rotations or
shape-key deltas. Convert back to each object's local coordinates after
remapping. Re-render at locked front/profile/rear cameras. Revalidate the
humanoid mapping, morphs, foot contact and pose clearance; a monotone
axis remap preserves ordering, not alignment through every animation.
No DCC or private character dependency. Run this file for synthetic tests.
"""
from bisect import bisect_right
from math import isfinite


def axis_map(anchors):
    """Return a piecewise-linear map; outlying values use the end slope."""
    pairs = tuple((float(a), float(b)) for a, b in anchors)
    if len(pairs) < 2 or not all(isfinite(v) for p in pairs for v in p):
        raise ValueError("at least two finite landmark pairs are required")
    src, dst = zip(*pairs)
    if any(a >= b for a, b in zip(src, src[1:])) or any(a >= b for a, b in zip(dst, dst[1:])):
        raise ValueError("landmarks must increase strictly in both spaces")
    slopes = tuple((b1-b0)/(a1-a0) for (a0,b0),(a1,b1) in zip(pairs,pairs[1:]))

    def evaluate(value):
        if not isfinite(value):
            raise ValueError("only finite positions can be mapped")
        i = max(0, min(len(slopes)-1, bisect_right(src, value)-1))
        return dst[i] + (value-src[i])*slopes[i]

    return evaluate


if __name__ == "__main__":
    from math import isclose
    move = axis_map(((0, 0), (1, 2), (3, 3)))
    assert [move(a) for a in (0, 1, 3)] == [0, 2, 3]
    assert isclose(move(.5), 1)
    assert isclose(move(2), 2.5)
    assert isclose(move(-1), -2) and isclose(move(4), 3.5)
    for fixture in ([(0,0)], [(0,0),(0,1)], [(0,0),(1,0)], [(0,0),(1,float("inf"))]):
        try:
            axis_map(fixture)
        except ValueError:
            pass
        else:
            raise AssertionError(f"accepted invalid landmarks: {fixture}")
    print("rest-space remap: synthetic checks passed")
