"""Inspect both screw lengths after GLB conversion, in mm. Check all 12 heads."""
from build import byid, cad, Path
import numpy as np
from math import cos,sin,pi,sqrt
from screw_mount import POINTS
from fan_mount import LEFT, RIGHT
paths=sorted(Path('GLB').glob('*.glb'))
assert len(paths)==5
for path in paths:
    data=byid(path.name)
    for idx,points,length,bearing in [(212,POINTS,30,-20),(13,LEFT,50,-40.3),(18,RIGHT,50,-40.3)]:
        m=cad(data[idx])
        if idx==212:
            m=m.rotate((90,0,0))
            points=[(x,-z) for x,z in points]
        for x,y in points:
            z=bearing-3.0
            b=m.ray_cast((x,y,z-1),(x,y,bearing))[0].position[2]
            assert abs(b-z-1.50)<.001
            for j in range(12):
                angle=j*pi/6
                hit=m.ray_cast((x,y,z+.5),(x+4*cos(angle),y+4*sin(angle),z+.5))
                assert abs(4*hit[0].distance-(1.25 if j%2 else 2.5/sqrt(3)))<.001
            part=min(m.decompose(),key=lambda p: abs(p.bounding_box()[0]+3-x)+abs(p.bounding_box()[1]+3-y))
            assert np.allclose(part.bounding_box(),[x-2.6,y-2.6,z,x+2.6,y+2.6,bearing+length],atol=.0002)
            p=part.to_mesh().vert_properties[:,:3].astype(float)
            r=np.linalg.norm(p[p[:,2]>bearing+3,:2]-[x,y],axis=1)
            assert abs(2*r.max()-3)<.001
        print(path.name,idx,len(points),'Ø3 x',length,'head Ø5.2 x 3 mm, hex AF2.5 mm depth 1.5 mm illustrative')
