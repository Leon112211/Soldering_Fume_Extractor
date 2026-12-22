"""Twin80 DuctEVA dual locators. Assembly mm, Y up. No baseline imports or writes."""
from pathlib import Path
import argparse
import struct
import numpy as np
from manifold3d import Manifold as M, Mesh

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'Twin80-Astra-DuctEVA'
FILES = {0:'Inlet/Inlet-D.stl', 7:'Parts/Drawer/Chamber-U.stl', 61:'Parts/Rear/01-upper.stl'}
XS = (-87.,87.)
ROWS = {0:(67.5,43.), 7:(21.5,47.)}  # design_id -> Z, original shoulder root
OLD = 15.
DT = np.dtype([('normal','<f4',3),('tri','<f4',(3,3)),('attr','<u2')])

def check(m):
    if m.is_empty() or m.volume() <= 0 or len(m.decompose()) != 1:
        raise ValueError('Expected one solid in assembly mm')
    return m

def read(path):
    raw = Path(path).read_bytes()
    if len(raw) != 84 + 50*struct.unpack_from('<I',raw,80)[0]:
        raise ValueError('Expected binary STL')
    t = np.frombuffer(raw,offset=84,dtype=DT)['tri']
    v,rev = np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    return check(M(Mesh(v, rev.reshape(-1,3).astype('uint32'))))

def write(m,path):
    q = check(m).to_mesh()
    t = q.vert_properties[q.tri_verts,:3]
    n = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    size = np.linalg.norm(n,axis=1)
    if size.min() <= 0:
        raise ValueError('Degenerate STL face')
    rec = np.zeros(len(t),dtype=DT)
    rec['normal'],rec['tri'] = n/size[:,None],t
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(b'Twin80 DualLocate / assembly mm'.ljust(80)+struct.pack('<I',len(t))+rec.tobytes())
    return read(path)

def rod(x,z,r,y0,y1):
    return M.cylinder(y1-y0,r,r,32).rotate((-90,0,0)).translate((x,y0,z))

def heights(m,x,z):
    return [h.position[1] for h in m.ray_cast((x,36,z),(x,62,z))]

def expect(m,x,z,ys):
    actual = heights(m,x,z)
    if len(actual)!=len(ys) or not np.allclose(actual,ys,atol=.0001,rtol=0):
        raise ValueError(f'Incompatible source at X{x} Z{z}, expected {ys}, got {actual}')

def upper(m):
    """Apply directly to the supplied upper shell, including independent fan edits."""
    for z,_ in ROWS.values():
        expect(m,OLD,z,[])
        expect(m,OLD+3.7,z,[])
        expect(m,OLD+3.9,z,[52.8,55.8])
        # Read both planes from the input. Avoid coplanar float32/64 steps.
        y0,y1 = heights(m,OLD+4,z)
        for x in XS:
            pad = rod(x,z,6,y0+.0001,y1-.0001)
            if (pad-m).volume() > .0001:
                raise ValueError(f'Insufficient solid land at X{x}, Z{z}')
        m = m + rod(OLD,z,4,y0,y1)
        for x in XS:
            m = m - rod(x,z,3.8,y0-1,y1+1)
        expect(m,OLD,z,[52.8,55.8])
    return check(m)

TOP = 55.8
CHAMFER = .50
RADIUS = 3.
BLEND = .80

def solid_locator(wall,x,z,root):
    """Sweep radial R0.8 fillets onto the existing faceted, sloped land."""
    n, steps = 64, 12
    angles = np.arange(n)*(2*np.pi/n)
    dx,dz = np.cos(angles),-np.sin(angles)
    radial_centre = RADIUS+BLEND
    # Roll the circle in each radial section, keeping it tangent to the
    # actual land rather than assuming that the top is horizontal.
    offsets = np.linspace(-.24,.24,49)
    support = []
    for offset in offsets:
        r = radial_centre+offset
        surface = [heights(wall,x+r*u,z+r*v)[-1] for u,v in zip(dx,dz)]
        support.append(np.array(surface)+np.sqrt(BLEND**2-offset**2))
    support = np.array(support)
    k = support.argmax(axis=0)
    assert k.min()>0 and k.max()<len(offsets)-1
    centre = support.max(axis=0)
    end = np.arccos(-offsets[k]/BLEND)
    rings = []
    def add(r,y):
        rings.append(np.column_stack((x+dx*r,np.broadcast_to(y,(n,)),z+dz*r)))
    # End the outer skirt slightly inside the parent wall for a clean union.
    r_outer = radial_centre+offsets[k]
    add(r_outer,root-1.5)
    for j in range(steps,-1,-1):
        a = end*j/steps
        add(radial_centre-BLEND*np.cos(a),centre-BLEND*np.sin(a)-(.006 if j==steps else 0))
    add(RADIUS,TOP-CHAMFER)
    add(RADIUS-CHAMFER,TOP)
    faces=[]
    last=(len(rings)-1)*n
    for a in range(last):
        b=a+1 if a%n!=n-1 else a+1-n
        faces.extend(((a,b,b+n),(a,b+n,a+n)))
    for j in range(1,n-1):
        faces.extend(((0,j+1,j),(last,last+j,last+j+1)))
    pin = M(Mesh(np.vstack(rings).astype('float32'),np.array(faces,dtype='uint32')))
    return check(pin)

def mate(m,design_id):
    z,root = ROWS[design_id]
    expect(m,OLD,z,[59.5,61])
    expect(m,OLD+2.5,z,[40,56])
    # Restore the flat wall and remove the old post above the wall.
    m = (m - rod(OLD,z,3.3,root,62)) + rod(OLD,z,1,40,root)
    expect(m,OLD,z,[40,root])
    for x in XS:
        through=heights(m,x,z)
        assert len(through)==2 and through[0]<root-1.5<through[1]
        land=rod(x,z,4.05,root-1.5,root-1.3)
        assert (land-m).volume()<.0001
        m+=solid_locator(m,x,z,root)
        expect(m,x,z,[through[0],TOP])
    return check(m)

def transform(items):
    """Return three replacements keyed by design_id. Input values are Manifolds in mm."""
    return {0:mate(items[0],0),7:mate(items[7],7),61:upper(items[61])}

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=BASE)
    p.add_argument('--upper',type=Path,help='alternate source upper STL, overrides --base for 61')
    p.add_argument('--out',type=Path,default=HERE)
    args = p.parse_args()
    src = {i:args.base/f for i,f in FILES.items()}
    if args.upper:
        src[61] = args.upper
    for i,m in transform({i:read(f) for i,f in src.items()}).items():
        dst = args.out/FILES[i]
        if dst.resolve() in [path.resolve() for path in src.values()]:
            raise ValueError('Select a separate output directory')
        print(i,dst,write(m,dst).volume())
