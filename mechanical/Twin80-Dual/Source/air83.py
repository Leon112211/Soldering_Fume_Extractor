from elbows import *
from upcheck import clearance
import shapely as sh
for d in rear.SIZES:
 m=stl_check(Path(f'Parts/Rear/Right{d}.stl'))[0]
 print(d,clearance(m,m.bounding_box()))
 bb=m.bounding_box()
 room=box(-115,146,-60,90,-320,-54.77)
 v=sorted((room-m).decompose(),key=lambda p:p.volume())
 print('cavities',len(v),v[0].bounding_box(),v[0].genus())
 assert len(v)==2 and v[0].genus()==0
 wall=v[0].min_gap(v[1],3)
 assert wall>=1.5,wall
 areas=[]
 for angle in np.linspace(0,90,97):
    a=v[0].translate((-114,0,78.76)).rotate((0,angle,0))
    sec=a.slice(0)^quad(-225,-60,-1,90)
    areas.append(sec.area())
 ref=(d-5.6)**2*math.pi/4
 print('Tightest wall',wall,'min area',min(areas),'outlet',ref,'ratio',min(areas)/ref,'largest area rise per step',max(np.diff(areas)))
 assert min(areas)/ref>.995
