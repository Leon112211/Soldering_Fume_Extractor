"""Illustrative ribbon envelopes only. No cable geometry in manufacturing assemblies."""
from Source.Rear.meshio80 import *
# x, y, z at center, theta = direction of ribbon in the XY plane.
def route(one):
    # Flat ribbons are parallel to the XY plane at fixed Z. Center-line
    # angles are counterclockwise from +X, and the two fans approach from opposite sides.
    start,z=(-76.,-32.35) if one else (76.,-18.35)
    points=[(start,41.075,z,0. if one else 180.)]
    def arc(x,y,r,a,b):
        for deg in np.linspace(a,b,1+int(abs(b-a))):
            theta=math.radians(deg)
            points.append((x+r*math.sin(theta),y-r*math.cos(theta),z,deg))
    if one:arc(13,45.075,4,0,90)
    else:arc(21,45.075,-4,180,90)
    arc(12,48.15,5,90,180)
    points.append((11,53.15,z,180))
    def face(p):
        x,y,z,a=p
        return [(x-d*math.sin(math.radians(a)),y+d*math.cos(math.radians(a)),z+e) for d in (-.6,.6) for e in (-2.4,2.4)]
    spans=[M.hull_points(face(a)+face(b)) for a,b in zip(points,points[1:])]
    m=M.batch_boolean(spans,__import__('manifold3d').OpType.Add).as_original().simplify(1e-5)
    assert len(m.decompose())==1
    length=np.linalg.norm(np.diff(np.array(points)[:,:3],axis=0),axis=1).sum()
    return m,length
def plug(one,end=11):
    z=-32.35 if one else -18.35
    return M.cube((end-.8,6.5,12)).translate((.8,49.9,z-6))
