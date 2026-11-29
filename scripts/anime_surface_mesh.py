"""Thin closed surface strips and overlapping rear panels for stylized hair."""
from math import cos, pi, sin

# The five outer samples describe two edge planes and a shallow central ridge.
# Three inner samples give the lock a real back surface and closed edges.
LEAF_SECTION = ((-1.,0.),(-.54,.26),(.05,.50),(.58,.31),(1.,0.),
                (.54,-.14),(.01,-.20),(-.55,-.13))
EXTRUDED_SECTION = ((-1.,0.),(-.61,.17),(-.05,.44),(.57,.28),(1.,0.),
                    (.62,-.095),(.07,-.13),(-.55,-.09))


def leaf_offsets(width, thickness, extruded=False):
    section = EXTRUDED_SECTION if extruded else LEAF_SECTION
    return [(u*max(.08,width),v*max(.08,thickness)) for u,v in section]


def rear_panels(profile, segments, taper):
    """Sweep broad rear faces that narrow into distinct silhouette-forming tips.

    The profile contains an envelope from the scalp to the tip. A separate
    short inner cap covers the background under the panels.
    """
    if len(profile) != 6 or len(taper) != segments or segments < 3:
        raise ValueError("Provide six envelope rows and one tip shape per segment")
    bands = []
    arc = pi/segments
    for i, (length, sweep) in enumerate(taper):
        angle = pi + (i+.5)*arc
        # Overlap the outer sections slightly. The exposed underside is
        # offset radially at each station.
        step_widths = (.34,.88,1.12,1.10,.78,.016)
        departures = (0.,.13,.33,.56,.82,1.)
        lifts = (-2.7,.2,1.8,2.9,3.3,2.3)
        rows = []
        for (cx,y,depth,rx,rd), width, t, lift in zip(
            profile, step_widths, departures, lifts, strict=True
        ):
            middle = angle + sweep*t + .09*(pi*1.5-angle)*(1.-t)
            row = []
            for across, z in EXTRUDED_SECTION:
                a = middle + arc*.50*width*across
                # The outer face extends farther at the flow ridge than at
                # the join. Keep the underside shallow to avoid rounded tubes.
                normal_offset = lift + 3.3*z
                row.append((cx+(rx+normal_offset)*cos(a),
                            y + t*length,
                            depth+(rd+normal_offset)*sin(a)))
            rows.append(row)
        bands.append(rows)
    return bands
