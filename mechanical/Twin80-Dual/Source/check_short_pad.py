"""Run in the rebuilt working directory, with BASE20 pointing to Flex.
All tests read the actual exported GLB vertices without snapping to a grid.
"""
from pathlib import Path
import os
import numpy as np
import shapely as sh
from build import M, Mesh, byid, read_glb, ids, flex_ids, same
from short_pad import pads

def mesh(node):
    return M(Mesh(node[3]*1000, node[4]))

def points(m):
    return m.to_mesh().vert_properties[:, :3].astype(float)

def audit():
    name = 'Desktop-A.glb'
    base = Path(os.environ['BASE20'])/'GLB'/name
    old = dict(zip(flex_ids(name), read_glb(base)))
    data = byid(name)
    foot = [62, *range(67,75), *range(83,99)]
    paths = sorted(Path('GLB').rglob('*-A.glb'))
    assert len(paths) == 13
    for path in paths:
        variant = dict(zip(ids(path.name), read_glb(path)))
        assert all(same(variant[i], data[i]) for i in foot)
        for i, node in variant.items():
            if i not in foot:
                x,y,z = (node[3]*1000).min(0)
                X,Y,Z = (node[3]*1000).max(0)
                # All pad poses lie within 31 mm of their respective pin.
                assert y > -51.3 or Z < -50.5 or z > 110.5 or X < -77 or x > 77, (path,i)
    parts = {i:mesh(data[i]) for i in foot}
    table = min(parts[i].bounding_box()[1] for i in range(67,71))
    lowest = min((n[3]*1000)[:,1].min() for i,n in data.items() if i not in range(67,71))
    print(f'13 GLBs, same legs and lower shell. Table Y={table:.4f}, folded clearance={lowest-table:.4f} mm')
    assert abs(lowest-table-1.45) < .0001
    print('corner  width x thickness   seat area / edge   shell   heel   long   long pad   continuous lower bound   opposite >=   table   deployed   peak lift')
    for k in range(4):
        s = (-1)**k
        pin = np.array([-65 if k<2 else 65, -57.05, -19.5 if s>0 else 79.5])
        def flat(obj):
            return obj.translate(-pin).rotate((15*s,0,0))
        seat = sh.Polygon(flat(parts[87+k]).slice(s*25.1499).to_polygons()[0])
        def ideal(r):
            # Circumscribed tangents at 1 degree intervals, including the axes.
            a = np.deg2rad(np.arange(.5,360,1))
            d = np.stack([np.cos(a),np.sin(a)],axis=1)
            return sh.Polygon([0,-6.8735]+np.sign(d)*[11.9-r,4.9-r]+d*r/np.cos(np.deg2rad(.5)))
        assert seat.contains(ideal(3.00))
        lo,hi=0.,3.00
        for _ in range(16):
            mid=(lo+hi)/2
            if seat.contains(ideal(mid)):
                hi=mid
            else:
                lo=mid
        assert hi < 1.02
        print('Corner %d, approximate minimum centred radius %.4f mm' % (k,hi))
        if k==0:
            print('Centred nominal R3.00 margin %.4f. R1.8 margin %.4f. Square corners fit: %s' %
                  (seat.boundary.distance(ideal(3.00)),seat.boundary.distance(ideal(1.8)),seat.contains(ideal(0))))
        for width,thick,m in [(10,1.5,mesh(old[95+k])),(9.8,2.,parts[95+k]),(9.8,2.5,pads(2.5)[95+k])]:
            f = flat(m)
            profile = sh.Polygon(f.slice(s*26).to_polygons()[0])
            v = points(f)
            assert np.max(abs(np.ptp(v,axis=0)-[23.8,width,thick])) < .0001
            if width==9.8:
                radial=np.maximum(np.abs(v[:,:2]-[0,-6.8735])-[8.9,1.9],0)
                assert len(v)==80 and np.max(abs(np.linalg.norm(radial,axis=1)-3))<.0001
            assert abs((v[:,2]*s).min()-25.15) < .0001
            assert abs((v[:,1].min()+v[:,1].max())/2+6.8735) < .0001
            assert seat.contains(profile) and abs(profile.area*thick-m.volume()) < .01
            assert abs((parts[87+k]^m).volume()) < .01
            edge = seat.boundary.distance(profile)
            q = points(m)-pin
            radius = np.linalg.norm(q[:,1:],axis=1).max()
            assert radius < 31 and q[:,1].max()+pin[1] < -51.3 and (s*q[:,2]).min()>24
            # At any angle the pin and pad are separated radially, other
            # left/right assemblies along X, and fore/aft assemblies along Z.
            assert np.linalg.norm(q[:,1:],axis=1).min()>25
            assert np.linalg.norm((points(parts[71+k])-pin)[:,1:],axis=1).max()<1.76
            opp = 0
            for i in (67,71,83,87,91,95):
                obj = parts[i+(k^1)]
                opp = max(opp,np.linalg.norm((points(obj)-pin-[0,0,99*s])[:,1:],axis=1).max())
                assert abs(points(parts[i+(k^2)])[:,0]-pin[0]).min()>108
            # 2.5 mm is an off-spec stress test only. The 2 mm nominal
            # part still clears the opposite leg by over 20 mm radially.
            assert 99-radius-opp > (19.9 if thick > 2 else 20)
            def turn(deg):
                return m.translate(-pin).rotate((s*deg,0,0)).translate(pin)
            # Rotate the pad backwards in the long leg's frame when the
            # short leg stays parked. This also checks independent leg poses.
            def measure(i, limit, start=0):
                return min(turn(a).min_gap(parts[i],limit) for a in range(start,106))
            gaps = [measure(62,2),measure(67+k,19),measure(83+k,2.2,-105),measure(91+k,16,-105)]
            # A point's displacement to the nearest 1 degree sample is
            # bounded by its arc length. Reserve another 0.001 mm numerically.
            # Refine 0..1 degree, where the front pads approach the shell.
            close = min(turn(a/100).min_gap(parts[62],2) for a in range(101))
            rest = measure(62,2,1)
            assert close >= gaps[0]-.0001
            floor = min(close-radius*np.deg2rad(.005),
                        min(rest,*gaps[1:])-radius*np.deg2rad(.5))-.001
            assert floor > .59
            deployed = turn(105)
            assert abs(deployed.bounding_box()[1]+57.05+25.15+thick)<.0001
            values = [profile.area,edge,*gaps,floor,99-radius-opp,m.bounding_box()[1]-table,
                      -55-deployed.bounding_box()[1],radius+2.05]
            print(f'{k}   {width:.1f} x {thick:.1f}   '+'   '.join(f'{x:.4f}' for x in values))
    print('PASS. mm, mm². Order: rear left, front left, rear right, front right. No preload or adhesive tolerances.')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    audit()
