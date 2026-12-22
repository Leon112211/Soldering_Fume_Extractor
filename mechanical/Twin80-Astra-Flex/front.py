"""Verify the four CleanFront faces by their original tilt planes."""
from Source.Rear.meshio80 import *
LIGHTS=[(1,'灯槽'),(2,'扩散罩'),(21,'COB 100 mm')]
# Orthonormal basis of the inclined plane Z - 0.29Y = 108 mm.
c=1/np.hypot(1,.29)
R=np.array([[1,0,0],[0,c,-.29*c],[0,.29*c,c]])
FACE=108*c
LOCATIONS=[(x,FACE*.29+y) for x in (-107.25,107.25) for y in (-21.5,21.5)]

def nose(a):
    return [(i,p[0]) for i,p in enumerate(a) if p[1]['g']=='nose']

def surfaces(a):
    """Clip whole projected triangles to each original footprint plus a 0.25 mm margin."""
    assert nose(a)==LIGHTS
    regions=[sh.box(x-3.25,y-6.25,x+3.25,y+6.25) for x,y in LOCATIONS]
    hits=[[] for _ in regions]
    errors=[0.]*4
    for i,(_,_,_,v,f) in enumerate(a):
        w=v.astype(float)*1000@R
        if w[:,2].max()<FACE-.0001 or np.max(abs(w[:,0]))<104:continue
        tri=w[f]
        lo=tri.min(axis=1)
        hi=tri.max(axis=1)
        for k,rect in enumerate(regions):
            x,y,X,Y=rect.bounds
            subset=tri[(lo[:,0]<X)&(hi[:,0]>x)&(lo[:,1]<Y)&(hi[:,1]>y)&(hi[:,2]>=FACE-.0001)]
            for t in subset:
                cut=sh.Polygon(t[:,:2]).intersection(rect)
                if cut.is_empty or cut.area<1e-12:continue
                # Every point of a plane on a triangle is bounded by its vertices.
                A=np.c_[t[:,:2],np.ones(3)]
                if abs(np.linalg.det(A))<1e-10:continue
                xy=sh.get_coordinates(cut)
                depth=np.c_[xy,np.ones(len(xy))]@np.linalg.solve(A,t[:,2])
                if depth.max()<FACE-.0001:continue
                err=np.max(abs(depth-FACE))
                assert i==(56 if k%2 else 57) and err<.0001,(i,k,t)
                assert np.cross(t[1]-t[0],t[2]-t[0])[2]>0
                hits[k].append(cut)
                errors[k]=max(errors[k],float(err))
    for k,rect in enumerate(regions):
        assert (rect-sh.union_all(hits[k])).area<1e-9
        assert abs(sum(q.area for q in hits[k])-rect.area)<1e-9
    return errors

