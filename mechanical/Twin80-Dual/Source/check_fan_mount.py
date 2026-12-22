"""Read back fan hardware, receivers and clearances in assembly millimetres."""
from pathlib import Path
import numpy as np
from build import byid, cad, M, Mesh, stl_check, STLS
from fan_mount import cyl, array, POINTS, LEFT, RIGHT, thread_contact

def receiver(s):
    assert len(s.decompose())==1
    for x,y in POINTS:
        hits=s.ray_cast((x,y,-1),(x,y,20))
        assert np.allclose([q.position[2] for q in hits],[11.2,13],atol=.0002)
        for z in [.1,3.1,11.1]:
            for a in np.arange(8)*np.pi/4:
                t=s.ray_cast((x,y,z),(x+2*np.cos(a),y+2*np.sin(a),z))[0]
                assert abs(t.distance*2-1.5)<.001
    print('Single solid, 8 pilots Ø3.0 depth 11.2, floor 1.8')
receiver(stl_check(Path(STLS[7]))[0])
sample=stl_check(Path('Parts/Samples/Fan-seat.stl'))[0]
assert abs(sample.ray_cast((79.75,35.75,0),(79.75,35.75,14))[0].position[2]-11.2)<.001
coupon=stl_check(Path('Parts/Samples/Pilot.stl'))[0]
for row in (0,1):
    for col in range(3):
        x,y=7+14*col,7+14*row
        assert abs(coupon.ray_cast((x,y,10),(x+2,y,10))[0].distance*4-(2.8+.1*col))<.001
        assert abs(coupon.ray_cast((x,y,14),(x,y,0))[0].distance*14-(11.2 if row else 11.5))<.001
print('Both pilot rows and cropped fan seat checked')
files=sorted(Path('GLB').glob('*.glb'))
assert len(files)==5
for f in files:
    d=byid(f.name)
    m={i:cad(d[i]) for i in [*range(7,19),61,62,147]}
    # Use original GLB vertices for the washer instead of rounding to 0.0001 mm.
    m[8]=M(Mesh(d[8][3]*1000,d[8][4]))
    receiver(m[7])
    assert len(m[8].decompose())==8
    assert len(m[13].decompose())==len(m[18].decompose())==4
    for i,pts in [(13,LEFT),(18,RIGHT)]:
        thread_contact(m[7],m[i],pts)
        assert np.allclose(m[i].bounding_box()[2::3],(-43.3,9.7),atol=.001)
        assert m[i].min_gap(m[147],12)>7.699
        for x,y in pts:
            annulus=cyl(x,y,3.99,-39.5,-39.49)-cyl(x,y,2.31,-40,-39)
            assert (annulus-m[i-4]).volume()<.0001
            w=cyl(x,y,4,-40.3,-39.5)-cyl(x,y,1.75,-41,-39)
            part=min(m[8].decompose(),key=lambda p: abs(p.bounding_box()[0]+4-x)+abs(p.bounding_box()[1]+4-y))
            assert abs((w-part).volume())+abs((part-w).volume())<.001
            assert abs((cyl(x,y,3,-95,-40.3)^part).volume())<.0001
            assert abs(part.min_gap(m[i],1))<.0001
            assert m[8].min_gap(m[147],12)>10.699
            path=cyl(x,y,1.50,-98,0)
            assert path.min_gap(m[i-4],2)>.680 and path.min_gap(m[i-1],2)>.928
            assert path.min_gap(m[8],1)>.249
        rotor=cyl(-44 if i==13 else 44,0,36.22,-35.305,-3.295)
        clear=rotor.min_gap(m[i],20)
        print('rotor envelope to hardware',i,clear)
        assert clear>12.2
    driver=array(cyl(0,0,5,-110,-59.0)+cyl(0,0,2,-59.0,-43.31))
    assert driver.min_gap(m[8],3)>.19
    gaps=[driver.min_gap(m[i],6) for i in [61,62]]
    assert min(gaps)>1.24
    print(f.name,'M3 flat 304 ID3.5 OD8 T0.8, penetration 9.7, tip gap 1.5, head gap ≥7.699, Ø4 bit, 15 mm reach beyond Ø10 holder after removing plate',gaps)
