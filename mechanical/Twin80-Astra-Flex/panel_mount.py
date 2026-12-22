"""Mirror-image push clips for the pristine Twin80 Flex 99 and 100.

In assembly mm, revise_upper(61) and apply(99, 100) before lid_mount.
Local x runs across the fascia, y points up and z points out along the
button axes. No corner hardware is included here.
"""
import math

from manifold3d import CrossSection, Manifold

ORIGIN = (0, 57.85762, 115.29852)
LEFT, RIGHT = -47.5, 26.5
THROAT = 12.73
TIP = 13.31
SEAT = 14.0
SHOULDER = 14.20


def local(m):
    return m.rotate((10, 0, 0)).translate(tuple(-q for q in ORIGIN))


def world(m):
    return m.translate(ORIGIN).rotate((-10, 0, 0))


def _rail(x0, x1, yz):
    """An extrusion in X with a section specified in (height, depth)."""
    section = CrossSection([yz])
    return section.extrude(x1-x0).transform(((0, 0, 1, x0),
                                            (1, 0, 0, 0),
                                            (0, 1, 0, 0)))


def _box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1-x0, y1-y0, z1-z0)).translate((x0, y0, z0))


def _root(center, r, sign):
    return [(center + sign*r*math.cos(i*math.pi/16), .0007 - r + r*math.sin(i*math.pi/16))
            for i in range(9)]


def spring():
    # Leave the square withdrawal face intact. Radius into the base on
    # both sides, short flat at crest, long insertion ramp on outer side.
    inside = _root(11.60, .13, 1)
    outside = _root(12.93, .40, -1)
    return _rail(LEFT, RIGHT, [
        (11.60, .35), *reversed(inside), (11.73, -16.6),
        (11.98, -16.9), (12.38, -16.9), (TIP, -14.60),
        (TIP, -SHOULDER), (12.53, -SHOULDER), *outside, (12.93, .35)])


def twin(m):
    return m + m.mirror((0, 1, 0))


def revise_upper(upper):
    """Truncate only the thin tip of the intake lip beneath the beam."""
    notch = _box(LEFT-.9, RIGHT+.9, -13.15, -11, -8, -2)
    return upper - world(notch)


def apply(cover, panel):
    """Pristine Flex design 99 and 100 in, two independent solids out."""
    # The lower latch seats behind the intake lip. Bridge to the left wall
    # and a new partition beyond H3, leaving the full pot bay open below.
    bridge = _rail(-53.8, 30, [
        (-17.3, -10), (-17.3, -17.4), (-13.65, -17.4),
        (-13.65, -SEAT), (-THROAT, -SEAT), (-THROAT, -10.4),
        (-13.13, -10)])
    left = _box(-53.8, -48.5, -17.3, -9, -17.4, -10)
    divider = _box(27.5, 30, -17.3, 12.6, -17.4, -10)
    cover += world(bridge + left + divider)
    # Resolve coincident GLB surfaces on the hidden rear face of the fascia
    # only. The roof surface and its original leading edge remain intact.
    skim = _box(-57, 57, -16, 16, -.1, .0004)
    panel -= world(skim)
    guide = _rail(LEFT-.60, RIGHT+.60, [
        (11, 1), (11, -17.40), (THROAT, -17.40),
        (THROAT, -.40), (13.13, 0), (13.13, 1)])
    pocket = _box(LEFT-.25, RIGHT+.25, 12.4, 13.50, -17.4, -SEAT)
    # Full clearance at the lower entrance prevents a false first click.
    port = _box(LEFT-.6, RIGHT+.6, -13.55, -11, -2, 1)
    cover -= world(guide + pocket + port)
    panel += world(twin(spring()))
    return cover, panel
