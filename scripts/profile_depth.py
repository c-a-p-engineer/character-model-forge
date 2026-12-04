"""Localize a sectional mesh's orthographic silhouette corrections.
Standard-library only. No source artwork, actor parameters or materials.
Depth increases from the front of a section toward its back.
"""
def localized_depth(cos_theta, front, back, smooth_front, smooth_back, front_power=8., back_power=8.):
    """Keep the observed axial contour without shearing a whole circumference.
    front/back are observed depths on one scan line, and smooth_* are locally
    smoothed stable envelopes. cos_theta=1 faces front, -1 faces away. Powers
    above 1 limit a sudden front contour change to the front-facing patch.
    This stabilizes nearby texture coordinates; it does not recover hidden shape.
    """
    if not -1 <= cos_theta <= 1:
        raise ValueError("cos_theta must be in [-1, 1]")
    if front > back or smooth_front > smooth_back or min(front_power,back_power)<1:
        raise ValueError("Invalid front/back interval or falloff power")
    c=cos_theta
    return ((smooth_front+smooth_back)/2 - (smooth_back-smooth_front)*c/2
            + (front-smooth_front)*max(c,0)**front_power
            + (back-smooth_back)*max(-c,0)**back_power)
