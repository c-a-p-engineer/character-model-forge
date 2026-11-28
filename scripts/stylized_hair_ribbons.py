"""Reference-guided rear hem and thin ribbons on a parameterized hair shell."""
from math import cos, exp, pi, sin

from stylized_face_flow import ramp


def hem_offset(angle, height_fraction, guides):
    if not pi < angle < 2 * pi:
        return 0.
    u = (angle - pi) / pi
    # Preserve closure. Pull the middle of the hem up between the tips.
    tips = max(exp(-((u - guide[-1][0]) / .042) ** 2) for guide in guides)
    edges = ramp(0., .12, u) * (1. - ramp(.88, 1., u))
    return edges * ramp(.62, .98, height_fraction) * (12. * tips - 7.)


def ribbon_rows(guide, surface, interpolate, samples=16):
    """Sweep a closed lenticular cross-section in angular/depth coordinates.

    Guide points give angular fraction, height along the shell and half-width.
    Roots start under the shell and a tapered tip extends past the hem.
    """
    rows = []
    stations = list(interpolate(guide, 7))
    for i, (u, height, width) in enumerate(stations):
        t = i / (len(stations) - 1)
        lift = -1.3 + 3.8 * ramp(0., .40, t)
        tip = 9. * ramp(.72, 1., t)
        thickness = .85 * (1. - .88 * ramp(.65, 1., t))
        row = []
        for j in range(samples):
            section = 2*pi*j/samples
            angle = pi * (1 + u + max(.001, width) * cos(section))
            x, y, depth = surface(height, angle)
            row.append((x, y + tip, depth + sin(angle) * (lift + thickness*sin(section))))
        rows.append(row)
    return rows
