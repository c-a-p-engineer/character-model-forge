"""Local orbital relief and continuous nape flow in stylized guide coordinates."""
from math import asin, cos, exp, pi, sin


def ramp(lo, hi, value):
    t = min(1., max(0., (value - lo) / (hi - lo)))
    return t * t * (3 - 2 * t)


def orbital_guides(apertures):
    guides = []
    for points in apertures:
        xs, ys = zip(*points, strict=True)
        center_x, center_y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        guides.append((center_x, center_y, (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2))
    return guides


def orbital_depth(x, y, frontal, eyes):
    """Recess the aperture and form a shallow brow and lower orbital rim."""
    relief = 0.
    for cx, cy, rx, ry in eyes:
        u, v = (x - cx) / rx, (y - cy) / ry
        if u*u + v*v >= 4.:
            continue
        transition = 1. - ramp(2., 4., u*u + v*v)
        aperture = -2.35 * exp(-1.15*u*u - 1.65*v*v)
        brow = 1.0 * exp(-1.45*u*u - 5.4*(v+.87)**2)
        cheek = .76 * exp(-1.30*u*u - 7.5*(v-.88)**2)
        relief += transition * (aperture+brow+cheek)
    return ramp(.15,.73,frontal)*relief


def orbital_rows(dense_profile, angular_samples, eyes):
    """Add local aperture loops without making the entire sphere denser."""
    levels = {round(row[1], 6) for row in dense_profile}
    angles = {2*pi*i/angular_samples for i in range(angular_samples)}
    for cx,cy,rx,ry in eyes:
        levels.update(round(cy+ry*t, 6) for t in (-1.25,-.8,-.36,0,.36,.8,1.25))
        row = min(dense_profile, key=lambda item: abs(item[1]-cy))
        for t in (-1.2,-.72,-.34,0,.34,.72,1.2):
            horizontal = (cx+rx*t-row[0])/row[3]
            if -1 < horizontal < 1:
                angles.add(pi/2-asin(horizontal))
    return sorted(levels), sorted(angles)


def rear_flow(y, rear_fraction):
    """Sweep a staggered sequence of grooves away from a crown part."""
    downward = ramp(55., 218., y)
    fan = rear_fraction+.12*sin(2*pi*rear_fraction)*downward
    phase = 2*pi*(11*fan+.20*sin(pi*downward)+.14*sin(3*pi*fan))
    valley = (.5+.5*cos(phase))**3
    return valley, downward


def rear_hair_offset(y, angle):
    if angle <= pi:
        return 0., 0.
    u = (angle-pi)/pi
    blend = ramp(0.,.17,u) * (1.-ramp(.83,1.,u))
    valley,downward = rear_flow(y,u)
    fade = ramp(65.,113.,y)*(1.-ramp(222.,232.,y))
    radius = -2.8*valley*blend*fade
    hem = (1.2-3.0*valley)*blend*downward*ramp(191.,224.,y)
    return radius,hem
