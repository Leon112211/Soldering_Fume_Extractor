"""Twin80 Astra. Mutually exclusive rear modules on a common magnetic seat. mm."""
from manifold3d import OpType
from Source.Rear.meshio80 import *
from dataclasses import dataclass
STLS=Path("Parts/Rear")
refs={t[1]["g"]:t for t in read_glb(Path("Source/Rear/necks.glb"))}
SIZES=(75,80,100,125)
F,K,B=-47.24,-51.00,-54.76 # chassis, mating plane, plate outside
X=96.6
MAG=[(x,y) for x in (-X,X) for y in (-37.5,-8.,8.,37.5)]
POST=[(x,y) for x in (-X,X) for y in (-26.,26.)]

V=quad(-88.4,-46.6,88.4,42.3)
U=quad(-92.5,44.8,92.5,65.)
G=quad(-90.5,-48.7,90.5,44.3)-quad(-88.9,-47.1,88.9,42.7)
def slab(section,z0,z1):return section.extrude(z1-z0).translate((0,0,z0))
def box(x,y,X,Y,z,Z):return slab(quad(x,y,X,Y),z,Z)
def many(ls):return M.batch_boolean(list(ls),OpType.Add)
def octagon(half):return CS([np.array(half+[(-x,y) for x,y in reversed(half)])])
def outer(x,y,d,s):return octagon([(x-d,y),(x,y+d),(x,67-s),(x-s,67)])
def array(part,pts):return many(part.translate((x,y,0)) for x,y in pts)
def hexes():
    a=np.radians(np.arange(30,390,60)); unit=np.column_stack((np.cos(a),np.sin(a)))
    result=[]
    for area,p,r,y0,rows,even,limit in [('exhaust',6.32,2.95,38.93,16,0,88.),('control',5.50,2.48,47.65,4,1,91.)]:
        for j in range(rows):
            y=y0+j*(1 if even else -1)*p*math.sqrt(3)/2
            for i in range(-19,20):
                x=(i+.5*((j+even)%2))*p
                h=unit*r+[x,y]
                if abs(h[:,0]).max()>limit or sh.Polygon(h).distance(sh.Point(DC))<8.8:continue
                result.append((area,x,y,h))
    return result
holes=hexes()
assert len(holes)==557 and sum(h[0]=='exhaust' for h in holes)==440
# Straight blind seats. Local +Z goes into the part from the seating face.
BORE=2.55
LEAD=.30
def pocket(depth):
    lead=M.cylinder(LEAD+.10,BORE+LEAD+.10,BORE,96).translate((0,0,-.10))
    return lead+cyl(0,0,BORE,LEAD,depth)
def cavity(sign,offset=0.):
    m=pocket(2.30 if not offset else 2.10)
    if sign<0:m=m.rotate((180,0,0))
    return m.translate((0,0,K+offset*sign))
def renew_shell(m,upper):
    points=[p for p in MAG if (p[1]>0)==upper]
    # CleanFront retains a buried potting key. Refill to the flat datum before drilling.
    fill=cyl(0,0,3.23,K,K+2.40)
    return ((m+array(fill,points))-array(cavity(1),points)).as_original().simplify(.00001)
def magnet_group(sign,points=MAG):
    z,Z=sorted([K+.30*sign,K+2.30*sign])
    return array(cyl(0,0,2.5,z,Z),points)
def housing(original,upper):
    # Clear both old insert bosses, then restore the rear sidewall at the cut.
    body=cad(original)
    half=box(-110,0 if upper else -60,110,70 if upper else 0,-56,-46)
    for x,y in MOUNTS:
        if (y>0)!=upper:continue
        body-=box(x-4.9,y-5.1,x+4.9,y+5.1,-48,-36.65)
        lo,hi=(98.2,102.25) if x>0 else (-102.25,-98.2)
        body+=box(lo,y-5.2,hi,y+5.2,-47,-44.6)
    # Extend the shell to the mating face. Keep the lid shoulder clear.
    face=outer(104.1821,-51.7916,8,9.3958)-V-U
    rim=slab(face,K,F)+slab(face^quad(-105,-55,105,58),F,-46.8)
    pin=cyl(0,0,2.8,K-1.5,K+.1)+M.cylinder(.5,2.3,2.8,64).translate((0,0,K-2))
    rim+=array(pin,POST)
    rim-=array(cavity(1),MAG)
    # Flat mating face. A10 is carried by each duct.
    for side in (-1,1):
        rim-=cyl(107*side,51,8.,K-.1,K+1.9)
    return body+(rim^half)
# A10: one die cut across both magnet banks, four relief holes at the alignment pins.
def ring(clearance):
    e=clearance
    outer=octagon([(94.6+.414214*e,-48.9-e),(101.3+e,-42.2-.414214*e),(101.3+e,44.35+e)])
    inside=quad(-89+e,-47.2+e,89-e,42.95-e)
    section=outer-inside
    for x,y in POST:section-=CS.circle(3.80-e,96).translate((x,y))
    return section
A10=ring(0)
RECESS=ring(.15)
def duct_magnets():
    mags=array(cyl(0,0,2.5,K-2.90,K-.90),MAG)
    return mags
def flange(d):
    blank=slab(outer(103.35,-51.,8.,9.),B,K)
    cells=CS([h[3] for h in holes if not d or h[0]=='control'])
    if d: cells+=V
    plate=blank-slab(cells,B-1,K+1)-cyl(*DC,7.1,B-1,K+1)
    if d:
        plate-=slab(RECESS,K-.8,K+.01)
        plate-=array(cavity(-1,.80),MAG)
    else:plate-=array(cavity(-1),MAG)
    plate-=array(cyl(0,0,3.1,K-2.35,K+1),POST)
    return plate
def profile(w,h,r,t):
    # One quadrant from the right midpoint to the top. Split at the exact
    # corner on the rectangular inlet. At the neck this is an 88-gon.
    if not r:
        x=np.r_[np.full(7,w),np.linspace(w,0,16)]
        y=np.r_[np.linspace(0,h,8),np.full(15,h)]
    else:
        a=h-r
        b=a+math.pi*r/2
        # Track the corner bisector while the corner radius is small, then
        # spread the samples uniformly for the circular end.
        mid=(a+b)/2
        end=b+w-r
        base=np.r_[np.linspace(0,mid,8)[:-1],np.linspace(mid,end,16)]
        s=base+(np.linspace(0,end,23)-base)*t*t
        theta=np.clip((s-a)/r,0,math.pi/2)
        x=w-r+r*np.cos(theta)-np.maximum(0,s-b)
        y=np.minimum(s,a)+r*np.sin(theta)
    x[-1]=y[0]=0
    p=np.column_stack((x,y))
    half=np.vstack([p[:-1],p[:0:-1]*[-1,1]])
    return np.vstack([half,-half])

def hood(d):
    # Start on the outside plate face, with no stand-off. The mouth has the
    # full rectangular clear opening V and the far end is a tilted pipe.
    assert d in SIZES
    length,dx,y1=(84.,12.,10.) if d==125 else (76.,0.,9.)
    angle=math.radians(12)
    axis=np.array([0,math.sin(angle),-math.cos(angle)])
    radius=(d-.8)/2
    def surface(wall):
        rings=[]
        R=radius-2.4+wall
        for t in np.linspace(0,1,33):
            u=t*t*(3-2*t)
            w=(88.4+wall)*(1-u)+R*u
            # Delay vertical expansion on the largest neck to clear the DC plug.
            height_blend=u**1.6 if d==125 else u
            h=(44.45+wall)*(1-height_blend)+R*height_blend
            y=-2.15+(y1+2.15)*u+length*math.tan(angle)*t*t*(t-1)
            x0,y0=profile(w,h,h*math.sin(t*math.pi/2),t).T
            rings.append(np.column_stack((dx*u+x0,y+y0*math.cos(angle*u),
                                          B-length*t+y0*math.sin(angle*u))))
        rings.append(rings[-1]+30*axis)
        return rings
    rings=surface(2.4)+surface(0)[::-1]
    # Join the outer envelope and reversed inner wall at both ends.
    v=np.vstack(rings).astype('float32')
    n=len(rings[0])
    a=np.arange(len(v))
    b=(a+n)%len(v)
    c=np.where(a%n==n-1,a+1-n,a+1)
    e=(c+n)%len(v)
    triangles=np.vstack((np.column_stack((a,b,e)),np.column_stack((a,e,c))))
    duct=M(Mesh(v,triangles.astype('uint32')))
    assert duct.volume()>0
    return flange(d)+duct
@dataclass
class Part:
    code:str
    name:str
    group:str
    color:str
    obj:M
    count:int=1
    stl:str=''
    def bake(self):
        m=self.obj.simplify(.00001)
        assert m.volume()>0 and len(m.decompose())==self.count,(self.code,m.status(),len(m.decompose()))
        if self.stl:v,t=save_stl(m,STLS/self.stl)
        else:
            p=m.to_mesh()
            v,t=p.vert_properties[:,:3].copy(),p.tri_verts.copy()
        rgb=[(int(self.color[i:i+2],16)/255)**2.2 for i in [0,2,4]]
        mat=dict(doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=rgb+[1.],metallicFactor=.45 if self.group in ('hardware','magnet') else .1,roughnessFactor=.64))
        return self.name,dict(g=self.code,c=self.color,category=self.group,pieces=self.count),mat,(v*.001).astype('<f4'),t.astype('<u4')
def fixed(baseline):
    # Reuse the retired fastener node slots to preserve all other source IDs.
    replaced={}
    lower=[]
    for upper,i,tag,title in [(True,61,'upper','上壳'),(False,62,'lower','下壳')]:
        shell=housing(baseline[i],upper)
        replaced[i]=Part(tag,title+' · 一体磁吸接口及定位柱', 'housing',baseline[i][1]['c'],shell,1,'01-'+tag+'.stl').bake()
        points=[(x,y) for x,y in MAG if (y>0)==upper]
        mag=Part(tag+'Mag',title+' Ø5×2 · N 朝 −Z','magnet','EC9840',magnet_group(1,points),4).bake()
        if upper:
            replaced[28]=mag
            sample=shell
        else:lower=[mag]
    items=[
        Part('ductSeal','外排罩内嵌 EVA · 覆盖八磁位','seal','219687',slab(A10,K-.8,K)),
        Part('moduleMag','换件侧 Ø5×2 · S 朝 +Z','magnet','46A8D1',magnet_group(-1),8)]
    for n,m in [('01-upper',sample),('02-screen',flange(0))]:
        coupon=m ^ box(80,20,108,43,-60,-46)
        save_stl(coupon.simplify(.00001),Path('Parts/Samples')/(n+'-sample.stl'))
    return replaced,lower+[p.bake() for p in items]
def module(d):
    if d:
        return Part(f'hood{d}',f'平接磁吸外排座 Ø{d} · 上仰 12°','quick','424557',hood(d),1,f'03-duct-{d}.stl').bake()
    return Part('screen','一体磁吸蜂窝板 · 440 + 117','quick','424557',flange(0),1,'02-screen.stl').bake()
