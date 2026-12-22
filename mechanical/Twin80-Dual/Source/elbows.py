"""Twin80 perpendicular outlets. Coordinates in mm, right = +X when viewed from inlet."""
from build import *
from wide_seal import ledge,pocket
import magnetic as rear
def sweep(d,wall):
    # Develop a rounded rectangle into a circular end over the full turn.
    radius=114.
    lead=24.
    R=(d-5.6)/2
    H={75:5,80:6,100:10,125:17}[d]
    rows=[];areas=[]
    for t in np.linspace(0,1,97):
        theta=t*math.pi/2
        c,s=math.cos(theta),math.sin(theta)
        u=t*t*(3-2*t)
        h=44.45+(R-44.45)*u
        r=h*math.sin(theta)
        a0=4*88.4*44.45
        area=a0+(math.pi*R*R-a0)*u
        w=(area+(4-math.pi)*r*r)/(4*h)
        rc=r+wall*math.sin(theta)
        xx,yy=rear.profile(w+wall,h+wall,rc,t).T
        y=-2.15+(H+2.15)*u
        x=radius*(1-c)+xx*c
        z=rear.B-lead-radius*s+xx*s
        rows.append(np.column_stack((x,y+yy,z)))
        areas.append(area)
    rows.insert(0, rows[0]+[0,0,lead])
    rows.append(rows[-1]+[32,0,0])
    return rows

def elbow(d,mode):
    assert mode in ['Right','Up'] and d in rear.SIZES
    right=mode=='Right'
    rad=(d-.8)/2
    x1={75:8,80:8,100:12,125:21}[d]
    y1={75:5,80:6,100:10,125:17}[d]
    length=82 if d!=125 else 93
    bend=rad+20
    anchor=np.array([x1,y1,rear.B-length])
    direction=np.array([1.,0.,0.]) if right else np.array([0.,1.,0.])
    rearward=np.array([0.,0.,-1.])
    run=max(30,(144 if right else 126)-bend-anchor@direction)
    def surface(wall):
        R=rad-2.4+wall
        rings=[]
        for t in np.linspace(0,1,39):
            u=t*t*(3-2*t)
            width=(88.4+wall)*(1-u)+R*u
            top=42.3+wall+(y1+R-42.3-wall)*u**(1.95 if d==125 else 1.35)
            bottom=-46.6-wall+(y1-R+46.6+wall)*u
            h=(top-bottom)/2
            x,y=rear.profile(width,h,h*math.sin(t*math.pi/2),t).T
            rings.append(np.column_stack((x+x1*u,y+(top+bottom)/2,np.full_like(x,rear.B-length*t))))
        for theta in np.linspace(0,math.pi/2,49)[1:]:
            p=anchor+bend*(direction*(1-math.cos(theta))+rearward*math.sin(theta))
            v=direction*math.cos(theta)-rearward*math.sin(theta)
            a,b=(v,np.array([0.,1.,0.])) if right else (np.array([1.,0.,0.]),v)
            rings.append(p+np.outer(x,a)+np.outer(y,b))
        rings.append(rings[-1]+run*direction)
        return rings
    if right:surface=lambda wall:sweep(d,wall)
    rings=surface(2.4)+surface(0)[::-1]
    v=np.vstack(rings).astype('float32')
    n=len(rings[0])
    a=np.arange(len(v)); b=(a+n)%len(v)
    c=np.where(a%n==n-1,a+1-n,a+1); e=(c+n)%len(v)
    f=np.vstack((np.column_stack((a,b,e)),np.column_stack((a,e,c))))
    pipe=M(Mesh(v,f.astype('uint32')))
    assert pipe.volume()>0
    flange=(rear.flange(d)+ledge(-51,-54.76))-slab(pocket,-51.7,-50.99)
    obj=(flange+pipe).as_original().simplify(.00001)
    assert len(obj.decompose())==1
    if right:return obj,np.array([146.,y1,rear.B-24-114]),32.
    return obj,anchor+bend*(direction+rearward)+run*direction,run

def generate():
    extra=[]
    for mode,caption in [('Up','垂直上出'),('Right','水平右出')]:
        (Path('GLB')/mode).mkdir(exist_ok=True)
        for d in rear.SIZES:
            f=f'Duct-{d}-A.glb'
            a=byid(f)
            m,end,run=elbow(d,mode)
            file=Path(f'Parts/Rear/{mode}{d}.stl')
            save_stl(m,file)
            p,*_=stl_check(file)
            name=f'外排罩 Ø{d} mm · {caption} · A10'
            n=a[147]=entry(a[147],m,name)
            (Path('GLB')/mode/f).write_bytes(write_glb(list(a.values())))
            v,i=n[3]*1000,n[4]
            extra.append([[147,mode+str(d),name,n[1]['g'],n[1]['c'],v.size,i.size],base64.b64encode(v.tobytes()+i.tobytes()).decode()])
            for j in (61,62,99,144,145,8,13,18,63,64):
                assert abs((p^cad(a[j])).volume())<.005,(mode,d,j)
            assert p.min_gap(cyl(-61,56.073,6,-350,-47),3)>1.09
            assert p.bounding_box()[1]>=-51.001
            assert run>=30
            print(mode,d,'axis end mm',np.round(end,3),'straight',round(run,3),'plate+body mm3',round(p.volume(),2))
    Path('turns.json').write_text(json.dumps(extra))
if __name__=='__main__':generate()
