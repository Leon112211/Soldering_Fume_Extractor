"""Rear entry along +Z. Printed receiver face at Z0, metal hardware in assembly mm."""
from screw_mount import PILOT_R,cap_screw
from manifold3d import Manifold as M, OpType
from Source.Rear.meshio80 import cyl

LEFT=[(x,y) for x in (-79.75,-8.25) for y in (-35.75,35.75)]
RIGHT=[(-x,y) for x,y in LEFT]
POINTS=LEFT+RIGHT
FAN_FACE=-39.5
WASHER_ID,WASHER_OD,WASHER_T=3.5,8.,.8  # purchased 304 stainless flat washer
FACE=FAN_FACE-WASHER_T
LENGTH=50.
TIP=FACE+LENGTH
PILOT=PILOT_R*2
DEPTH=11.20

def array(m,points=POINTS):
    return M.batch_boolean([m.translate((x,y,0)) for x,y in points],OpType.Add)

def hardware():
    screw=cap_screw(LENGTH).translate((0,0,FACE))
    washer=(cyl(0,0,WASHER_OD/2,FACE,FAN_FACE)
            -cyl(0,0,WASHER_ID/2,FACE-.1,FAN_FACE+.1))
    assert len(screw.decompose())==len(washer.decompose())==1
    return screw,washer

def apply(items,bell):
    # Merge the mating Z3 faces. Retain both bell surfaces; locally fill
    # the eight former clearance holes before drilling blind pilots.
    wall=items[7]+bell
    assert len(wall.decompose())==1
    seat=(cyl(0,0,2.65,0,2.8)+cyl(0,0,4,2.5,12.7)
          + M.cylinder(.3,4,3.7,64).translate((0,0,12.7)))
    wall=(wall+array(seat))-array(cyl(0,0,PILOT/2,-.1,DEPTH))
    items[7]=wall.as_original().simplify(.00001)
    screw,washer=hardware()
    items[8]=array(washer)
    items[13]=array(screw,LEFT)
    items[18]=array(screw,RIGHT)

def thread_contact(receiver,screws,points):
    hit=receiver^screws
    band=cyl(0,0,1.505,-.001,TIP+.001)-cyl(0,0,PILOT/2-.004,-1,11)
    assert abs((hit-array(band,points)).volume())<.0001
    for x,y in points:
        v=(hit^cyl(x,y,1.51,-1,11)).volume()
        assert abs(v)<.005,v
    return hit.volume()

def coupon():
    # One notch for the housing, two for the fan. Each row increases along X.
    bar=M.cube((42,28,14))
    for row in (0,1):
        y=7+14*row
        for k in range(3):
            bar-=cyl(7+14*k,y,(PILOT-.2+.1*k)/2,14-(DEPTH if row else 11.5),15)
        for k in ([-1.4,1.4] if row else [0]):
            bar-=cyl(0,y+k,.85,-1,15)
    return bar
