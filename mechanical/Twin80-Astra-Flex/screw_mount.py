"""Twin80, assembly mm. Nominal metal self-tapper, no inserts."""
from math import sqrt, sin, cos, pi, asin
from manifold3d import Manifold as M, OpType, CrossSection as CS

POINTS = [(-95, -22), (95, -22), (-99, 84), (99, 84)]
FACE, LENGTH = -20., 30.
HEAD_R, HEAD_H = 3., 2.60
THREAD_R, CLEAR_R = 1.5, 1.75
PILOT_R, DEPTH = 1.25, 11.5
PITCH = 1.2   # illustrative thread only, pending supplier selection


def _ax(y, end, r, top=None, n=64):
    return (M.cylinder(end - y, r, r if top is None else top, n)
            .rotate((-90, 0, 0)).translate((0, y, 0)))


def _four(part):
    return M.batch_boolean([part.translate((x, 0, z)) for x, z in POINTS], OpType.Add)


def _rib(x,z):
    # XZ profile. Blend into both the Ø10 post and the inside wall at X107.5.
    c=abs(x)
    R=.8
    b=1.5+R
    a=c+sqrt((5+R)**2-b*b)
    theta=asin(b/(5+R))
    top=[(c+4,1.78)]
    for j in range(13):
        t=theta+(pi/2-theta)*j/12
        top.append((a-R*cos(t),b-R*sin(t)))
    for j in range(13):
        t=pi*j/24
        top.append((107.5-R+R*sin(t),b-R*cos(t)))
    top.append((108,b))
    profile=CS([[(u,-v) for u,v in top]+top[::-1]])
    body=M.extrude(profile,54).rotate((90,0,0)).translate((0,0,z))
    # Embed 1 mm into the existing floor slope, keep exterior untouched.
    body=body.trim_by_plane((-1,1,0),-152/sqrt(2))
    return body if x>0 else body.mirror((1,0,0))


def _tower(x,z):
    sign=1 if x>0 else -1
    axis=x+sign*(1 if z>0 else 0)
    start=abs(axis)+3
    bridge=M.cube((108-start,18,9)).translate((start,0,z-4.5))
    if x<0:bridge=bridge.mirror((1,0,0))
    return _ax(0,18,6).translate((axis,0,z))+bridge


def pan_screw(length):
    """Head bears at local Z=0. Nominal Ø3 self-tapper pointing along +Z."""
    head=M.revolve(CS([[(0,0),(HEAD_R,0),(HEAD_R,1.46),(2.95,1.73),
                        (2.78,2),(2.45,2.25),(1.95,2.45),(1.42,HEAD_H),(0,HEAD_H)]]),64)
    head=head.mirror((0,0,1))
    # Socket across flats 2.00, depth 1.50, bearing web 1.10.
    socket=M.cylinder(1.75,2/sqrt(3),2/sqrt(3),6).translate((0,0,-HEAD_H-.25))
    head-=socket
    # Same illustrative thread form, partial thread on the long fan screw.
    steps=24
    turns=14 if length>30 else 24
    start=length-turns*PITCH+.24
    polar=[]
    for i in range(steps):
        r={0:THREAD_R,1:THREAD_R,2:1.31,steps-1:1.31}.get(i,1.06)
        t=2*pi*i/steps
        polar.append((r*cos(t),r*sin(t)))
    thread=M.extrude(CS([polar]),turns*PITCH,steps*turns-1,360*turns).translate((0,0,start))
    thread ^= (M.cylinder(length-2,1.60,1.60,64)
               + M.cylinder(2,1.60,.32,64).translate((0,0,length-2)))
    shank=M.cylinder(start+.16,THREAD_R,THREAD_R,64)
    screw=head+shank+thread
    assert len(screw.decompose())==1
    return screw


def apply(upper, lower):
    for x,z in POINTS:
        upper+=_tower(x,z)
        lower+=_rib(x,z)
    upper-=_four(_ax(-1,DEPTH,PILOT_R))
    # The original 6.8 mm counterbore terminates at Y=-20. Preserve its
    # annular flat land. Length of a pan-head screw is measured from this face.
    lower-=_four(_ax(FACE,1,CLEAR_R))
    screw=pan_screw(LENGTH).rotate((-90,0,0)).translate((0,FACE,0))
    return upper.as_original().simplify(1e-5),lower,_four(screw)


def check_thread(upper, screw, step=0):
    """Confine intentional self-tapping interference to annuli in the four pilots."""
    hit=upper^screw
    if step>=10:
        assert abs(hit.volume())<.001
    else:
        allowed=_four(_ax(-.001,10.001-step,1.503)-_ax(-.01,10.01,1.245))
        assert abs((hit-allowed).volume())<.0001
        if not step:
            for x,z in POINTS:
                v=(hit^_ax(-1,11,2).translate((x,0,z))).volume()
                assert 1.55<v<1.7,v
    return hit.volume()
