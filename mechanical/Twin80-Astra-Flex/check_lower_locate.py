"""Run after build.export() from the Flex directory, with this script and lower_locate on sys.path.
Optional first argument: path to the previous Flex package for local change checks.
"""
import sys
from pathlib import Path
import numpy as np
from build import M, STLS, box, byid, cad, stl_check
import lower_locate as loc


def cylinder(x, z, lo, hi, r):
    return M.cylinder(hi-lo, r, r, 96).rotate((-90, 0, 0)).translate((x, lo, z))


def local_masks(i):
    for mask in loc.regions(i):
        if i == 62:
            mask -= box(-89.5,89.5,-55,-49.51,10,80)
        yield mask


def unchanged_around_seats(s, old):
    for i in (0, 7, 62):
        assert s[i].genus() == old[i].genus() or i in (7,62)
        for v in (s[i]-old[i], old[i]-s[i]):
            if i == 7:v ^= box(-102,102,-56,56,13.01,33)
            # Restrict the comparison to the local area if the screws also changed.
            if i == 62:
                v ^= box(-94, 94, -60, -41, 13, 76)
                v -= box(-94,94,-44.61,-43.89,33.48,55.52)  # lower rail only
            for mask in local_masks(i):
                v -= mask
            assert abs(v.volume()) < .001, (i, v.volume())
    for x in (-87, 87):
        for z in (21.5, 67.5):
            # Intersecting the original outside faces would also invalidate
            # this test, even if a new face were hidden inside the design mask.
            for u in np.linspace(x-5.6, x+5.6, 25):
                for w in np.linspace(z-5.6, z+5.6, 25):
                    def outer(m):
                        return m.ray_cast((u, -65, w), (u, -42, w))[0].position[1]
                    assert abs(outer(s[62])-outer(old[62])) < .0001


def verify(s, label):
    shell = s[62]
    assert all(len(s[i].decompose()) == 1 for i in (0, 7, 62))
    for i, z, mouth, floor, base in [(0, 67.5, -44.5, -48.5, -43.8),
                                     (7, 21.5, -47.4, -49.5, -47.4)]:
        tip = floor + .35
        for x in (-87, 87):
            local = box(x-6, x+6, -52, -41, z-6, z+6)
            pin, seat = s[i] ^ local, shell ^ local
            assert abs(seat.min_gap(pin, 1) - .35) < .0002
            # Full bottom disk, circular wall, one-piece pin, both chamfers.
            assert (cylinder(x,z,-50.749,floor-.001,3.5)-seat).volume() < 1e-6
            assert (cylinder(x,z,floor+.001,mouth+.1,3.39)^seat).volume() < 1e-6
            assert (cylinder(x,z,floor-.1,mouth-.31,5.48)
                    - cylinder(x,z,floor-.2,mouth,3.41) - seat).volume() < 1e-6
            assert (cylinder(x,z,tip+.401,base+.001,2.99)-pin).volume() < 1e-6
            for dx, y in [(0,tip),(2.59,tip),(2.8,tip+.2),(2.99,tip+.39)]:
                hits = s[i].ray_cast((x+dx,-51,z),(x+dx,-38,z))
                assert len(hits)==2 and abs(hits[0].position[1]-y)<.0002
            for dx, y in [(0,floor),(3.39,floor),(3.5,mouth-.2),(4,mouth),(5.4,mouth-.2)]:
                hits = shell.ray_cast((x+dx,-60,z),(x+dx,-40,z))
                assert len(hits)==2 and abs(hits[-1].position[1]-y)<.0002
            band = box(x-5,x+5,tip+.45,mouth-.35,z-5,z+5)
            gap = (pin^band).min_gap(seat^band,1)
            assert abs(gap - .4*np.cos(np.pi/64)) < .0002
            # Test an entire vertical sweep enclosing the pin as it disengages.
            assert (cylinder(x,z,tip,-41,3.01)^shell).volume() < 1e-6
            print(label, i, x, z, 'engagement', round(mouth-tip,2),
                  'radial gap', round(gap,5), 'skin >=', round(floor+50.75,2))
        for dy in [*np.linspace(0, 5, 51), *range(6, 56)]:
            assert abs((s[i].translate((0,dy,0)) ^ shell).volume()) < .001, (label,i,dy)
    print(label, 'vertical lift against lower case 0–55 mm, 101 poses per part')


def main():
    data = byid('Desktop-A.glb')
    stl = {i: stl_check(Path(STLS[i]))[0] for i in (0, 7, 62)}
    verify(stl, 'STL')
    verify({i: cad(data[i]) for i in stl}, 'GLB')
    # These masks enclose all new material and stay clear of the drawer,
    # its front and rear pads, the port gasket, and the folded feet.
    for i in stl:
        for r in local_masks(i):
            for j in (3,4,8,19,20,21,22,63,64,65,212,*range(67,75),*range(83,99)):
                assert r.min_gap(cad(data[j]), 1) > .2, (i,j)
            assert (r ^ box(-104,340,-46.1,51,32.5,56.5)).volume() < 1e-6
    if len(sys.argv)>1:
        old = {i: stl_check(Path(sys.argv[1])/STLS[i])[0] for i in stl}
        unchanged_around_seats(stl, old)
        print('Local STL deltas within masks and 2500 unchanged exterior probes')


if __name__ == '__main__':
    main()
