"""COB lead routing in mm, +Z front. No harness in production meshes."""
from Source.Rear.meshio80 import *
from manifold3d import OpType
def rounded(pts,radii):
    p=np.array(pts,float)
    a=[p[0]]
    for (u,v,w),r in zip(zip(p,p[1:],p[2:]),radii,strict=True):
        d=v-u;d/=np.linalg.norm(d)
        e=w-v;e/=np.linalg.norm(e)
        theta=math.acos(np.clip(d@e,-1,1))
        start=v-d*r*math.tan(theta/2)
        assert (start-a[-1])@d>0,(start,a[-1])
        normal=(e-d*(d@e))/math.sin(theta)
        a.extend(start+r*(math.sin(t)*d+(1-math.cos(t))*normal) for t in np.linspace(0,theta,21))
    return np.array([*a,p[-1]])
def local(t,h):
    # Tangent along the 3.906 mm planar facet and inward emitting normal.
    ty,tz=np.array([1.4,3.647])/np.hypot(1.4,3.647)
    return 41+ty*t-tz*h,110.3525+tz*t+ty*h

def route(s):
    # Keep H4 pin order, invert the departure heights for right-side routing.
    x=55.8+.8*s
    y,z=local(-.70*s,.90)
    end=-10.763+1.0*s
    return rounded([(50.03,y,z),(x,y,z),(x,45.15,107.55),(x,45.15,89),
                    (x,58.3,89),(x,58.3,77-s),(end,58.3,42-2*s),
                    (end,58.3,19),(end,52.76,12),(end,52.76,8.5)],
                   [2.65,3.2,5,5,9,11,5,5])
def wire(p):
    v=np.gradient(p,axis=0);v/=np.linalg.norm(v,axis=1)[:,None]
    a=np.array([0.,1.,0.]);rings=[]
    for w,d in zip(p,v):
        a=a-d*(a@d);a/=np.linalg.norm(a)
        b=np.cross(d,a)
        rings.append([w+.5*(math.cos(t)*a+math.sin(t)*b) for t in np.linspace(0,2*np.pi,16,endpoint=False)])
    return M.batch_boolean([M.hull_points(a+b) for a,b in zip(rings,rings[1:])],OpType.Add).as_original().simplify(1e-5)
