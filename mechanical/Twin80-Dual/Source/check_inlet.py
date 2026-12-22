"""Read the final assembly and printable parts back. No flow performance assumed."""
from build import *
from smooth_wall import _profiles
import cob
def flank(m,side,sign):
    q=m.to_mesh()
    v=q.vert_properties.astype(float)
    f=q.tri_verts
    x,y,z=v.T
    region=(side*x>78)&(abs(y)<39.6)&(z<=107.001+.29*y)
    tri=v[f]
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    return tri[region[f].all(1)&(normal[:,0]*side*sign>0)&(tri[:,:,2].max(1)>=70)]
def caps(tris,side,sign):
    v,f=np.unique(tris.reshape(-1,3),axis=0,return_inverse=True)
    f=f.reshape(-1,3)
    e=set(zip(f.ravel(),np.roll(f,-1,axis=1).ravel()))
    i,j=np.array([(i,j) for i,j in e if (j,i) not in e]).T
    k=len(v)
    v2=v.copy();v2[:,0]+=side*sign*6
    g=np.vstack([f,f[:,::-1]+k,np.c_[j,i,i+k],np.c_[j,i+k,j+k]])
    obj=M(Mesh(np.vstack([v,v2]).astype('float32'),g[:,::-1].copy().astype('uint32')))
    assert obj.volume()>0 and not obj.is_empty()
    return obj
def verify(m,side):
    skin=flank(m,side,1)
    air=flank(m,side,-1)
    inner=air[(abs(air[:,:,1])<=35.8).all(1)]
    wall=caps(inner,side,-1).min_gap(caps(skin,side,1),5)
    z=np.linspace(70,105,701)
    x=_profiles(air,[0],z)[0]
    turns=abs(np.diff(np.degrees(np.arctan(np.diff(x)/.05))))
    angle=turns[(z[1:-1]>79)&(z[1:-1]<94)].max()
    print('Side',side,'Y0 half width, Z, peak turn (deg), flank wall (mm)',round(x.min(),4),z[np.argmin(x)],round(angle,3),round(wall,4))
    assert wall>1.60 and 89.20<x.min()<89.35 and angle<6
    return x
d=byid('Desktop-A.glb')
import lamp_fit
assert not {1,2}.intersection(d)
s={i:cad(d[i]) for i in (0,24,61)}
s[0]=stl_check(Path(STLS[0]))[0]
xs=[verify(s[0],k) for k in (-1,1)]
print('Centre minimum width',np.min(xs[0]+xs[1]))
m=s[0]
# Compare entire restored roof with the original, except the necessary outlet hole.
ref=cad(read_glb(I/'CleanFront.glb')[0])
zone=box(-77,77,38,49,89,120)
expected=(ref^zone)-lamp_fit.opening()
actual=m^zone
error=(actual-expected).volume()+(expected-actual).volume()
print('Restored roof symmetric difference vs original (mm3)',error)
assert error<.05
strip=M(Mesh(d[24][3]*1000,d[24][4]))
assert abs(strip.volume()-300)<.01 and abs((strip^m).volume())<.0001
assert strip.min_gap(lamp_fit.opening(),5)>2.99
sweep=M.batch_hull([strip,strip.translate((0,-10,0))])
assert abs((sweep^m).volume())<.0001
# Measure the whole planar footprint via projected triangles, not just a centre ray.
tangent=np.array([0,1.4,3.647])/np.hypot(1.4,3.647)
normal=np.array([0,-tangent[2],tangent[1]])
def local(obj):
    q=obj.to_mesh()
    return (q.vert_properties[q.tri_verts].astype(float)-[0,41,110.3525])@np.array([[1,0,0],tangent,normal]).T
for obj in [m,M(Mesh(d[0][3]*1000,d[0][4]))]:
    for part in [strip,obj]:
        tri=local(part)
        planes=tri[(abs(tri[:,:,2])<.00025).all(1)]
        face=sh.union_all(sh.polygons(planes[:,:,:2]))
        supported=face.intersection(sh.box(-50,-1.5,50,1.5)).area
        print('Bond surface mm2',round(supported,5),'peak plane error mm',round(abs(planes[:,:,2]).max(),7))
        assert supported>299.995
# Bound true normal wall thickness along the intact planar facet.
thickness=[]
for x in (-49,-20,0,25,49):
    for t in np.linspace(-1.5,1.5,61):
        origin=np.array([x,*cob.local(t,0)])
        hits=obj.ray_cast(origin+.1*normal,origin-5*normal)
        assert len(hits)==2
        thickness.append(np.linalg.norm(np.subtract(hits[1].position,hits[0].position)))
print('Under strip 305 normal probes mm',min(thickness),max(thickness))
assert min(thickness)>2.5
# Before final forming, pull the bare ends vertically through the case.
for sign in (-1,1):
    p=cob.route(sign)
    start=np.argmin(np.linalg.norm(p-[55.8+.8*sign,50.15,89],axis=1))
    straight=cob.wire(np.vstack([p[:start+1], [55.8+.8*sign,80,89]]))
    gap=min(straight.min_gap(s[61].translate((0,dy,0)),2) for dy in np.linspace(0,12,25))
    print('Vertical lead',sign,'minimum clearance at 25 positions',gap)
    assert gap>.7
print('PASS')
