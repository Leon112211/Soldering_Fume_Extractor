"""02, assembly coordinates in mm. Add support on the inside only."""
from manifold3d import Manifold as M, CrossSection as CS, OpType

def supports(a, thickness):
    assert thickness in (20, 30)
    thin = thickness == 20
    flat = a.rotate((-90, 0, 0))  # section coordinates X, Z, -Y

    def inside(blank, top):
        # Discard any disconnected space below the floor or in the outer bevel.
        return M.batch_boolean([s for s in (blank-a).decompose()
                                if s.bounding_box()[4] > top-.001 and s.volume()>.00001], OpType.Add)

    def extend(x, X, z, Z, y=-21, bottom=-50.51):
        window = CS.square((X-x, Z-z)).translate((x,z))
        section = (flat.slice(-y-.1) ^ window).simplify(.00001)
        prism = section.extrude(y-bottom).translate((0,0,-y)).rotate((90,0,0))
        return inside(prism,y)

    def ramp(part, side, face, wall):
        # One-to-one slope. Keep the original contact face and recess by 0.35.
        start = face+.35
        points = [(side*start,-21),(side*wall,-21-(wall-start)),(side*wall,-21)]
        return part ^ CS([points[::side]]).extrude(100)

    front = extend(-107.5,-99,55,59)
    yield 'L1', ramp(front,-1,100.5,107.5) if thin else front
    yield 'L2', extend(-107.5,-99,37,52,-34)
    yield 'L3', ramp(extend(-107.5,-99,.5,31.5),-1,101,107.5)
    yield 'L4', extend(-101.87,-98,-46.8,-44.6,-27,-44.6)
    side = extend(100,107.5,.5,31.5 if thin else 26.95,-21,-50.01)
    yield 'R1', ramp(side,1,101,107.5)
    if thin:
        yield 'R2', ramp(extend(100,104,57.05,57.95),1,100.5,104)
    # Under the boss only. The protected bore exceeds the 2.55 radius pocket
    # and reaches outside the shell. The entrance chamfer is beyond the pad.
    z, radius, wall = (60.75,3.55,104) if thin else (65.75,3.72,103.6)
    pad = M.cube((wall-102,49.01-32.825,2*radius)).translate((102,-49.01,z-radius))
    bore = M.cylinder(25,2.65,2.65,128).rotate((0,90,0)).translate((103.2499,-32.825,z))
    yield 'R3', inside(pad,-32.825)-bore

def reinforce(shell, thickness):
    parts = dict(supports(shell, thickness))
    for name,part in parts.items():
        print('02',name,round(part.volume(),5),'mm3')
    result = shell + M.batch_boolean(list(parts.values()),OpType.Add)
    return result.as_original().simplify(.00001)
