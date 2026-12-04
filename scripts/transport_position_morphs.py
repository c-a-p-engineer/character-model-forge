"""Transport a base surface and its position morph targets through a point warp."""
import numpy as np

def transport_position_morphs(base, deltas, warp):
    """Move each target endpoint; do not warp a delta as if it were a point.

    Guarantees consistent geometry at weight zero and at each full endpoint.
    For a nonlinear warp, intermediate weights and blends need independent QA.
    """
    base=np.asarray(base,dtype=float)
    if base.ndim!=2 or base.shape[1]!=3 or not np.isfinite(base).all():
        raise ValueError('base must be finite (N,3) positions')
    def move(p):
        q=np.asarray(warp(p),dtype=float)
        if q.shape!=base.shape or not np.isfinite(q).all():
            raise ValueError('warp output must match input and be finite')
        return q
    moved=move(base).copy()
    out=[]
    for delta in deltas:
        x=np.asarray(delta,dtype=float)
        if x.shape!=base.shape or not np.isfinite(x).all():
            raise ValueError('position morph delta must match base and be finite')
        out.append(move(base+x)-moved)
    return moved,out
