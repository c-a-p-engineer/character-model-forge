"""Bounded anime face relief and a continuous tapered bob hem."""
from math import cos, exp, pi, sin

from stylized_face_flow import ramp, rear_flow


def face_relief(x, y, midpoint, frontal):
    """Join the nose, cheeks and chin into the same surface as the eyelids."""
    u = x-midpoint
    cheek = 1.20*exp(-((abs(u)-28.)/17.)**2 - ((y-182.)/11.)**2)
    bridge = 1.1*exp(-(u/8.2)**2 - ((y-177.)/13.)**2)
    tip = 3.8*exp(-(u/6.1)**2 - ((y-188.)/4.4)**2)
    under = -.85*exp(-(u/8.8)**2 - ((y-195.)/3.4)**2)
    chin = 1.25*exp(-(u/19.)**2 - ((y-216.)/6.5)**2)
    return (cheek+bridge+tip+under+chin) * ramp(.28,.95,frontal)


def layered_lens(angle, width, depth):
    """Gently crowned thin lock with a shallow underside and fine edges."""
    horizontal = cos(angle)
    height = sin(angle)
    curved = (max(0.,height)**1.65*(1. + .09*horizontal) if height>=0
              else .44*height)
    return width*horizontal, depth*curved


def cap_hem(y, angle):
    """Warp terminal rings so each edge tapers into a shorter inner return.

    Back-lobe phase follows the existing atlas flow. Valleys retract in depth
    while the tapered tips break the lower boundary of the same surface.
    """
    front = ramp(.02,.62,sin(angle))
    lower = ramp(175.,224.,y)
    if sin(angle) >= 0:
        return -10.5*front*lower, -13.0*front*lower
    u = (angle-pi)/pi
    valley,_ = rear_flow(min(y,223.),u)
    blend = ramp(.0,.12,u)*(1.-ramp(.88,1.,u))
    # Apply most strongly at the visible outer lip, fading into the return.
    lip = ramp(191.,219.,y)*(1.-ramp(220.,232.,y))
    tuck = -4.4*blend*valley*lip
    tooth = blend*lip*(3.1-9.2*valley)
    return tuck,tooth
