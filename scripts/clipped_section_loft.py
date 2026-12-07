"""Closed clipped-rectangle loft for visual rigid-avatar panels.

Sections are (distance, lateral_center, depth_center, half_width, half_depth).
The caller supplies an origin plus three orthonormal directions in its DCC.
Compute frame and covers as separate closed lofts, then assign their rigid
weights. Export, render and sample clearance before adopting the geometry.
No Blender dependency. This returns geometry in section coordinates:
(lateral, depth, distance). Bevel and normals can be applied in the DCC.
"""
from math import isfinite

PROFILE = ((-.74,-1),(.74,-1),(1,-.60),(1,.60),(.74,1),(-.74,1),(-1,.60),(-1,-.60))


def clipped_section_loft(sections):
    sections = tuple(sections)
    if len(sections) < 2:
        raise ValueError("a loft needs at least two sections")
    if any(not all(map(isfinite, s)) or s[3] <= 0 or s[4] <= 0 for s in sections):
        raise ValueError("finite sections with positive widths and depths required")
    if any(a[0] >= b[0] for a, b in zip(sections, sections[1:])):
        raise ValueError("section distances must increase")
    vertices = [
        (u + w*x, v + d*y, t)
        for t,u,v,w,d in sections for x,y in PROFILE
    ]
    n = len(PROFILE)
    faces = [tuple(reversed(range(n)))]
    for k in range(len(sections)-1):
        a=k*n
        b=a+n
        for i in range(n):
            j=(i+1)%n
            faces.append((a+i,a+j,b+j,b+i))
    faces.append(tuple(range(len(vertices)-n,len(vertices))))
    return vertices,faces


if __name__ == "__main__":
    from collections import Counter
    v,f=clipped_section_loft([(0,0,0,1,1),(1,0,0,.8,1.2),(2,.1,0,.7,.7)])
    assert len(v)==24 and len(f)==18
    edges=Counter(tuple(sorted((a,b))) for p in f for a,b in zip(p,p[1:]+p[:1]))
    assert set(edges.values())=={2}
    assert len(v)-len(edges)+len(f)==2
    print("clipped loft fixture: closed genus-0 volume")
