"""Shared fan passage, assembly mm. +X is the right side when looking into the inlet. Use the FAN1/FAN2 side."""
from Source.Rear.meshio80 import *
XC,ZC=16.,-25.35
W,H,R=14.,21.,2.
def fills():
    return sum([M.cube((10,2.5,16)).translate((x-5,42,-24)) for x in (-92,92)],M())
def revise(shell,rr):
    healed=(shell+fills()).as_original().simplify(1e-5)
    # Flat 2.50 mm shelf. 0.4 x 45-degree entry break, both faces.
    def profile(d):
        return rr(XC-W/2-d,-ZC-H/2-d,XC+W/2+d,-ZC+H/2+d,R+d)
    tool=profile(0).extrude(5).translate((0,0,41))
    for face,sign in [(42,1),(44.5,-1)]:
        tool+=M.hull_points([(x,z,face+sign*dy) for d,dy in [(.5,-.1),(0,.4)] for x,z in profile(d).to_polygons()[0]])
    return (healed-tool.rotate((-90,0,0))).as_original().simplify(1e-5)
