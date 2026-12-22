"""Extend left features and both right screw bosses of 01. Assembly mm. Bed at Y63.4."""
from build import M, CS, box, quad, slab

def supports(upper):
    # Use actual stock sections, including the offset front pilot and T30 rebates.
    flat = upper.rotate((-90,0,0))
    def profile(y, x, X, z, Z):
        return flat.slice(.1-y) ^ quad(x,z,X,Z)
    def reach(section, y, top):
        return slab(section,-top-.1,-y+.1).rotate((90,0,0))
    def web(y, z, Z, ribs, end):
        # 1:1 ramp from the full shoulder to the wall. The ribs are set back
        # from all locating faces. No ledge at the split between T30 lands.
        s = profile(y,-107.5,-99,z,Z)
        # Each step needs its own slope to avoid extending contact faces.
        x = s.bounds()[0]
        breaks = sorted(set(z for loop in s.to_polygons() for _,z in loop))
        shape = M()
        for lo,hi in zip(breaks,breaks[1:]):
            if hi-lo < .0001:
                continue
            X = (s ^ quad(-108,lo,-98,hi)).bounds()[2]
            shape += slab(CS([[(x,y),(X,y),(x,y+X-x)]]),lo,hi)
        for a,b in ribs:
            shape += box(x,end,y,52.95,a,b)
        return shape
    yield '1',reach(profile(27,-102,-98.2,-46.8,-44),27,42)
    yield '2',reach(profile(18,-107.5,-88,-29,-15),18,42)
    shelf = web(21,.5,31.5,[(3,4.8),(14.6,16.4),(25,26.8)],-101.8)
    yield '3', shelf
    stop = web(34,37,52,[(38.6,40.4),(48.6,50.4)],-104.15)
    lip = reach(profile(21,-107.5,-103.85,55,59),21,52.8)
    lip += web(21,55,59,[],-104)
    yield '4', stop + lip
    yield '5',reach(profile(18,-107.5,-93,77,91),18,52.8)

    # Sample the drawer side independently. Preserve its opening, magnetic
    # sockets, wiring and the 1 mm front pilot offset. No other features copied.
    yield 'rear-right',reach(profile(18,88,107.5,-29,-15),18,42)
    yield 'front-right',reach(profile(18,93,107.5,77,91),18,52.8)

def extend(upper):
    for _,part in supports(upper):
        upper += part
    return upper.as_original().simplify(.00001)

def port_slope(upper, thickness):
    """Grow from the Y21 edge of the chamber land. Keep the stepped drawer cut."""
    assert thickness in (20,30)
    def wedge(start, wall, z, end):
        section = CS([[(start,21),(wall,21),(wall,21+wall-start)]])
        return slab(section,z,end)
    if thickness == 20:
        slope = wedge(101,107.5,.5,23) + wedge(101,104,23,31.5)
    else:
        slope = wedge(101,107.5,.5,18) + wedge(101,103.6,18,26.95)
        slope += wedge(105.25,107.5,18,19.25)
    return (upper+slope).as_original().simplify(.000001)
