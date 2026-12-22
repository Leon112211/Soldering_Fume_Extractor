"""Twin80 Flex control cover (design 99), assembly coordinates in mm.

After cob.revise, set items[99] = edge_cover.apply(cad(old[99])) and
include 99 in CHANGED. Keep 100 intact. For Parts/Control/A-Trial.stl
keep a pristine source instead of re-cutting the previous output:
    prints[Path("Parts/Control/A-Trial.stl")] = edge_cover.apply(stl_check(source)[0])
A union of the two GLB nodes after rounding coordinates leaves tiny shells.

Flex baseline check (mm): the original raised roof fits R9.0005 rear and
R6.0000 sides. Only the sharp outer deck edges are cut. Both sides at Z=50
and the normal sections through Z=-40 fit R1.500 +/-0.0005 on readback.
The cut removes 14.519 mm^3 within |X| 94.185..100.470, Y 66.530..67.001,
Z -47..99.940. Both bounding boxes and genera are unchanged. The combined
print passes stl_check (4240 triangles), with 0.340 mm^3 symmetric difference
against the reloaded GLB pair (Flex limit 0.522 mm^3).
"""
import math

import numpy as np
from manifold3d import CrossSection, Manifold


RADIUS = 1.5
SEGMENTS = 20


def _cutter(taper: float) -> Manifold:
    """Right side. At Y=67 its sharp edge runs on X=100+taper*(Z+32)."""
    # Work normal to the edge so even the receding tail gets a true R1.5.
    g = math.hypot(1, taper)
    theta = math.atan(g)  # side plane is X+Y = 167+taper*(Z+32)
    center = np.array([-RADIUS * math.tan(theta / 2), 67 - RADIUS])
    a = np.linspace(0, theta, SEGMENTS + 1)
    arc = center + RADIUS * np.column_stack((np.sin(a), np.cos(a)))
    # Extend the terminal chords through the stock planes. This lets the
    # boolean find their intersections despite GLB/STL float32 rounding.
    arc[0] += arc[0] - arc[1]
    arc[-1] += arc[-1] - arc[-2]
    profile = CrossSection([np.vstack((arc, [5, 65], [5, 70], [-2, 70]))])
    return (profile.extrude(200).translate((0, 0, -40))
            .rotate((0, math.degrees(math.atan(taper)), 0))
            .translate((100, 0, -32)))


def apply(m: Manifold) -> Manifold:
    """Round both deck-to-bevel edges of 99 or the original fused A-Trial."""
    # The raised housing already has R9 at the rear and R6 at the shoulders.
    # Intersecting the two cuts gives a continuous mitre at the tail break.
    side = _cutter(0) + _cutter((100 - 94.8684) / 15)
    return m - side - side.mirror((1, 0, 0))
