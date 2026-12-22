"""Independent STL checks, assembly mm. Run from Twin80-Astra-Flex."""
from pathlib import Path
import hashlib, json, struct
import numpy as np
from manifold3d import Manifold as M, Mesh, Error

def solid(vertices, faces):
    m = M(Mesh(np.ascontiguousarray(vertices,dtype=np.float32), np.ascontiguousarray(faces,dtype=np.uint32)))
    if m.status() != Error.NoError or m.is_empty() or m.volume() <= 0:
        raise ValueError(f"Invalid solid {m.status()}")
    return m

def stl(path):
    raw=Path(path).read_bytes()
    n=struct.unpack_from('<I',raw,80)[0]
    if len(raw)!=84+50*n: raise ValueError(path)
    triangles=np.ndarray((n,3,3),dtype='<f4',buffer=raw,offset=96,strides=(50,12,4)).copy()
    v,f=np.unique(triangles.reshape(-1,3),axis=0,return_inverse=True)
    m=solid(v,f.reshape(-1,3))
    if len(m.decompose())!=1: raise ValueError(f"{path} not one solid")
    print(f"{path} sha256={hashlib.sha256(raw).hexdigest()[:16]} tris={n} solid=1 V={m.volume():.4f}")
    return m,v.astype(float)

def rays(m,p,q,k):
    return [round(h.position[k],5) for h in m.ray_cast(p,q)]

import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--baseline',action='store_true',help='explicitly expect previous Ø10 bosses / inserts, for self-test only')
old=parser.parse_args().baseline
failed=[]
def check(ok,label):
    if not ok:
        failed.append(f'{site} {label}')
        print('  FAIL',label)

def glb_nodes():
    path='GLB/Desktop-A.glb'
    raw=Path(path).read_bytes()
    print(f'{path} sha256={hashlib.sha256(raw).hexdigest()[:16]} (mates only)')
    size,=struct.unpack_from('<I',raw,12)
    g=json.loads(raw[20:20+size])
    def data(idx):
        a=g['accessors'][idx]
        b=g['bufferViews'][a['bufferView']]
        if b.get('byteStride') or b.get('buffer',0): raise ValueError(b)
        offset=28+size+b.get('byteOffset',0)+a.get('byteOffset',0)
        comp={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        return np.frombuffer(raw,dtype=comp,count=a['count']*{'VEC3':3,'SCALAR':1}[a['type']],offset=offset).reshape(-1,3)
    for node in g['nodes']:
        if {'translation','rotation','scale','matrix','children'} & node.keys(): raise ValueError(node)
        p,=g['meshes'][node['mesh']]['primitives']
        v=data(p['attributes']['POSITION'])*1000.
        yield node['extras']['g'],node['name'],v,data(p['indices'])

def block(a,b,y,Y,z,Z):
    return M.cube((abs(a-b),Y-y,Z-z)).translate((min(a,b),y,z))

def probe(x,z,low,high,r):
    return M.cylinder(high-low,r,r,128).rotate((-90,0,0)).translate((x,low,z))

def vol(m):
    v=abs(m.volume())
    if m.status()!=Error.NoError or not np.isfinite(v): raise ValueError(m.status())
    return v

def overlap(m,n): return vol(m^n)

def fit(p):
    q=np.array(p)
    origin=q.mean(0)
    q=q-origin
    a,b,c=np.linalg.lstsq(np.c_[2*q,np.ones(len(q))],np.sum(q*q,axis=1),rcond=None)[0]
    center=origin+[a,b]
    radius=np.sqrt(c+a*a+b*b)
    err=np.max(abs(np.linalg.norm(q-[a,b],axis=1)-radius))
    return (*center,2*radius,err)

def circle(v,x,z,y,low,high):
    rr=np.hypot(v[:,0]-x,v[:,2]-z)
    p=v[(abs(v[:,1]-y)<0.0003)&(rr>low)&(rr<high)][:,[0,2]]
    if len(p)<8: return (np.nan,)*4
    return fit(p)

def bore(m,x,z,y,r,tol):
    # Probe all directions including facet interiors, independent of STL vertex spacing.
    for a in np.arange(48)*np.pi/24+.0025:
        hits=m.ray_cast((x,y,z),(x+(r+.8)*np.cos(a),y,z+(r+.8)*np.sin(a)))
        if not hits or abs(hits[0].distance*(r+.8)-r)>tol: return False
    return True

def bridge(m,x,z,s,y0,y1,x0,w,inner):
    # Width normal to the wall connection, plus a solid gauge through both joints.
    widths=[]
    for y in np.linspace(y0,y1,7):
        for u in np.linspace(x0,106.6 if w==3 else 107.3,4):
            hits=rays(m,(s*u,y,z-6),(s*u,y,z+6),2)
            if len(hits)==2 and abs(sum(hits)/2-z)<.01: widths.append(hits[1]-hits[0])
            else: widths.append(0.)
    core=block(s*inner,s*107.7,y0,y1,z-w/2+.015,z+w/2-.015)
    missing=vol(core-m)
    print(f'  wall web Y[{y0:.2f},{y1:.2f}] Z width {min(widths):.3f}..{max(widths):.3f}, missing core {missing:.6f} mm³')
    return max(abs(np.array(widths)-w))<.02 and missing<.001

def review(x,z):
    s=1 if x>0 else -1
    a=abs(x)
    # At all four posts, the pilot ends inside continuous roof stock.
    extended = not old
    h = (52.8 if z>0 else 42) if extended else (14 if old else 18)
    limit = (55.8 if z>0 else 44.5) if extended else h
    ends=rays(up,(x,-1,z),(x,limit+1,z),1)
    if len(ends)!=2:
        check(False,f'blind depth or roof {ends}')
        return
    d,outer=ends
    print(f'  pilot depth {d:.4f}, height {h:.4f}, uninterrupted stock {outer-d:.4f}')
    check(np.allclose(ends,[7 if old else 11.5,limit],atol=.001),'pilot depth / boss height')
    # Fit the exposed arc only (exclude web terminations). Use hole axis as reference.
    for y in [0,h]:
        p=vu[(abs(vu[:,1]-y)<.0003)&(s*vu[:,0]<=a+.001)&(s*vu[:,0]>=a-7)&(abs(vu[:,2]-z)<6.1)]
        arc=p[np.hypot(p[:,0]-x,p[:,2]-z)>3][:,[0,2]]
        cx,cz,od,err=fit(arc) if len(arc)>=8 else (np.nan,)*4
        shift=(cx-x)*s
        print(f'  Y={y:g} OD {od:.4f} XZ=({cx:.4f},{cz:.4f}) outward {shift:.4f} fit error {err:.5f}')
        check(abs(od-(10 if old else 12))<.01 and abs(shift-(1 if z>0 and not old else 0))<.01 and abs(cz-z)<.01 and err<.01,'outside circle')
    # Check exposed arc along height, even if endpoints alone would fit.
    center=x+(s if z>0 and not old else 0)
    for y in [.04,h/2,h-.04]:
        radii=[]
        for t in np.linspace(-1.56,1.56,37):
            hits=up.ray_cast((center-8*s*np.cos(t),y,z+8*np.sin(t)),(center,y,z))
            radii.append(8*(1-hits[0].distance) if hits else 0)
        check(max(abs(np.array(radii)-(5 if old else 6)))<.03,f'outside arc Y={y:.2f}')
    diameter=4 if old else 3.0
    for y in [0,d]:
        hx,hz,hole,err=circle(vu,x,z,y,.2,2.15)
        print(f'  Y={y:g} pilot Ø{hole:.4f} XZ=({hx:.4f},{hz:.4f})')
        check(max(abs(hx-x),abs(hz-z),abs(hole-diameter),err)<.005,'pilot diameter / axis')
    check(all(bore(up,x,z,y,diameter/2,.012) for y in np.linspace(.02,d-.02,9)),'pilot internal sections')
    check(bridge(up,x,z,s,.05,h-.05,106.15 if z>0 else 102.,7 if old else 9,a+2.9),'upper wall connection')
    # Mid-span vertical profile identifies rib start/end independently of bottom bevel.
    mid=s*(a+5+107.5)/2
    span=rays(lo,(mid,-56,z+.037),(mid,1,z+.037),1)
    print('  lower mid-web Y boundaries',span)
    if old:
        check(len(span)==2 and span[1]<-42,'old lower wall gap')
    elif len(span)==2 and abs(span[-1])<.001 and span[0]<-43:
        # Check uninterrupted stock through the floor bevel below the rectangular gauge.
        for u in np.linspace(a+4.55,107.42,12):
            for dz in [-1.475,.013,1.475]:
                hits=rays(lo,(s*u,-60,z+dz),(s*u,1,z+dz),1)
                check(len(hits)==2 and hits[0]<-48 and abs(hits[-1])<.001,f'web to floor X={s*u:g}, Z={z+dz:g}')
        start=-43.
        end=span[-1]-.05
        check(start<end and bridge(lo,x,z,s,start,end,a+5.5,3,a+4.35),'lower 3 mm wall connection')
    else:
        check(False,'no lower wall rib')
    rings=[]
    for y,D in [(-55,6.8),(-20,6.8),(-20,3.5),(-.15,3.5)]:
        cx,cz,dd,err=circle(vl,x,z,y,D/2-.05,D/2+.05)
        rings.append(dd)
        check(max(abs(cx-x),abs(cz-z),abs(dd-D),err)<.005,f'lower ring Y={y:g} Ø{D:g} XZ=({cx:.3f},{cz:.3f}) D={dd:.3f}')
    for r in (1.81,2.2,2.95,3.32):
        for a in np.arange(16)*np.pi/8:
            u,w=x+r*np.cos(a),z+r*np.sin(a)
            check(np.allclose(rays(lo,(u,-21,w),(u,-19,w),1),[-20],atol=.001),'flat bearing face')
    print(f'  Y −55/−20 access Ø{rings[0]:.4f}/{rings[1]:.4f}, flat seat Ø{rings[1]:.4f}→{rings[2]:.4f}, through Ø{rings[3]:.4f}')
    check(all(bore(lo,x,z,y,3.4,.02) for y in [-54.95,-48,-40,-31,-20.01]),'access Ø6.8 × 35')
    check(all(bore(lo,x,z,y,1.75,.008) for y in [-19.99,-14,-9,-4,-.16]),'through Ø3.5')
    # Cylinder sweeps cover all axial withdrawals, including the driver and the Ø6 head.
    driver=probe(x,z,-85,-23.01,2)
    sweep=probe(x,z,-85,-20.01,3)
    clear=overlap(sweep,lo)
    print(f'  Ø4 driver minimum gap {driver.min_gap(lo,3):.5f} mm, overlap {overlap(driver,lo):.6f}, Ø6 withdrawal overlap {clear:.6f} mm³')
    check(clear<.001 and overlap(driver,lo)<.001,'tool / head withdrawal')
    check(overlap(probe(x,z,-85,-.001,1.5),lo)<.001,'shank swept envelope')
    check(all(overlap(sweep,n)<.001 for _,_,n in mates),'withdrawal vs other parts')
    # Restrict clearance to the boss and web. Other shell features intentionally touch the inlet.
    for label,m,y,Y in [('upper',up,0,h-.001),('lower',lo,-43,0)]:
        local=m^block(x-s*7,s*107.45,y,Y,z-6.2,z+6.2)
        if local.is_empty(): raise ValueError('empty clearance crop')
        mate='inlet' if z>0 else 'fans'
        gap=min(local.min_gap(n,15) for n in ([inlet] if z>0 else fans))
        print(f'  {label} boss to {mate} minimum {gap:.5f} mm')
        check(0.0001<gap<15,f'{label} to {mate} clearance')

site='assembly'
print('BASELINE SELF-TEST' if old else 'NEW DESIGN CHECK','| mm, mm³ | numerical tolerances only')
up,vu=stl('Parts/Rear/01-upper.stl')
lo,vl=stl('Parts/Rear/01-lower.stl')
inlet,_=stl('Inlet/Inlet-D.stl')
fans=[]
bolts=[]
inserts=[]
mates=[('inlet','Inlet-D STL',inlet)]
foot=0
for group,name,v,f in glb_nodes():
    if group in ('upper','lower','inlet'): continue
    if group=='pcb':
        # PCB surface meshes need not be solids. Confirm AABB exclusion from all four changed sites.
        check(v[:,1].min()>19 or np.max(abs(v[:,0]))<88,'PCB envelope near boss '+name)
        continue
    n=solid(v,f)
    if group=='fans': fans.append(n)
    if group.startswith('foot'): foot=max(foot,float(np.max(abs(v[:,0]))))
    if group=='caseBolt': bolts.extend(n.decompose())
    elif group=='caseInsert': inserts.extend(n.decompose())
    else: mates.append((group,name,n))
check(len(fans)==10,'fan components')
check(0<foot<91.52,'foot sweep')
print(f'Foot X clearance to access cylinder with ±0.08 play {95-3.4-foot-.08:.4f}')
for x,z in [(-99,84),(99,84),(-95,-22),(95,-22)]:
    site=f'({x:+d},{z:+d})'
    print(site)
    review(x,z)

site='assembly'
v=overlap(up,lo)
print(f'Upper/lower overlap {v:.7f} mm³')
check(v<.001,'shell intersection')
for label,m,expected,count in [('upper',up,'screw',4),('lower',lo,'footpin',4)]:
    known=[]
    peak=(0.,'none')
    for group,name,n in mates:
        v=overlap(m,n)
        if group==expected and ((6.06<v<6.08) if expected=='screw' else (.44<v<.46)):
            known.append(v)
        else:
            peak=max(peak,(v,name))
            check(v<.001,f'{label} vs {name} {v:.6f} mm³')
    print(f'{label} vs {len(mates)} mates, unchanged {expected} overlaps {np.round(known,5)}, max other {peak[0]:.6f} mm³ ({peak[1]})')
    check(len(known)==count,'reference contacts '+expected)

check(len(bolts)==4,'four case bolts')
check(len(inserts)==(4 if old else 0),f'GLB contains {len(inserts)} inserts')
axes=set()
for b in bolts:
    bounds=np.array(b.bounding_box()).reshape(2,3)
    x,_,z=bounds.mean(axis=0)
    axes.add((round(float(x),3),round(float(z),3)))
    bottom,tip=bounds[:,1]
    check(abs(bottom+23.0)<.001 and np.allclose(np.ptp(bounds,axis=0)[[0,2]],5.2,atol=.001),'Ø5.2 cylinder crown Y−23')
    check(abs(tip-(5 if old else 10))<.001,'tip clearance')
    low=overlap(lo,b)
    high=up^b
    unwanted=vol(high-probe(x,z,-.001,11.5,1.51))
    print(f'Bolt ({x:.2f},{z:.2f}) tip Y={tip:.3f} bottom gap={(7 if old else 11.5)-tip:.3f} lower={low:.6f} upper={vol(high):.6f} outside Ø3.02 thread envelope={unwanted:.6f} mm³')
    check(low<.001 and unwanted<.001 and vol(high)<.005,'nominal clearance only')
check(axes=={(-99,84),(99,84),(-95,-22),(95,-22)},'GLB bolt axes')
for n in inserts: check(overlap(n,up)<.001,'insert vs upper')
print(f'{"FAIL" if failed else "PASS"} ({len(failed)} failures) {"baseline only" if old else "new design"}')
raise SystemExit(int(bool(failed)))
