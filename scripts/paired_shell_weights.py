"""Validate matching skin influences for corresponding inner and outer surfaces."""
from math import isfinite


def normalized_influences(joints, weights, tolerance=1e-6):
    """Aggregate repeated joint indices; zero-weight slots aren't influences."""
    if len(joints) != len(weights) or len(joints) == 0:
        raise ValueError("joint and weight slots must match")
    totals = {}
    for joint, weight in zip(joints, weights):
        if int(joint) != joint or joint < 0 or not isfinite(weight) or weight < 0:
            raise ValueError("expected nonnegative joint indices and finite nonnegative weights")
        if weight > 0:
            totals[joint] = totals.get(joint, 0.) + weight
    if abs(sum(totals.values())-1) > tolerance:
        raise ValueError("weights do not sum to one")
    return totals


def pair_mismatches(joints, weights, pairs, tolerance=1e-6):
    """Return (inner vertex, outer vertex) pairs whose effective weights differ.

    Joint indices must refer to the same skin, or have been converted to a
    common palette. Use pairing from mesh construction, not nearest vertices.
    """
    if not isfinite(tolerance) or tolerance < 0 or len(joints)!=len(weights):
        raise ValueError("invalid tolerance or joint/weight array length")
    out = []
    for a,b in pairs:
        if not 0<=a<len(weights) or not 0<=b<len(weights):
            raise IndexError("invalid paired vertex index")
        a0=normalized_influences(joints[a],weights[a],tolerance)
        b0=normalized_influences(joints[b],weights[b],tolerance)
        if any(abs(a0.get(q,0)-b0.get(q,0))>tolerance for q in a0.keys()|b0.keys()):
            out.append((a,b))
    return out
