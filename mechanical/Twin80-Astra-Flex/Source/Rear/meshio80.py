"""GLB/STL helpers adapted from Twin80-IntegratedRear/build_rear.py."""
from pathlib import Path
import hashlib, json, math, struct
import numpy as np
from manifold3d import Manifold as M, Mesh, CrossSection as CS
import shapely as sh

OUT = Path(__file__).resolve().parent
REMOVE = (28,29,30,31,34,35,36)   # 32/33 are four housing screws and four inserts
DC = (-61,56.073)
MOUNTS = [(x,y) for x in (-97,97) for y in (-16,16)]

def read_glb(path):
    return decode_glb(path.read_bytes())

def decode_glb(raw):
    magic,version,n,size,kind=struct.unpack_from('<4sIIII',raw)
    assert (magic,version,n,kind)==(b'glTF',2,len(raw),0x4e4f534a)
    d=json.loads(raw[20:20+size])
    assert d['scenes'][0]['nodes']==list(range(len(d['nodes'])))
    def get(i):
        a=d['accessors'][i]
        v=d['bufferViews'][a['bufferView']]
        assert not v.get('byteStride') and a['componentType'] in (5126,5125)
        return np.frombuffer(raw,'<f4' if a['componentType']==5126 else '<u4',
                             count=a['count']*(3 if a['type']=='VEC3' else 1),
                             offset=28+size+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3).copy()
    items=[]
    for node in d['nodes']:
        assert not set(node).intersection({'matrix','translation','rotation','scale','children'})
        p,=d['meshes'][node['mesh']]['primitives']
        assert p.get('mode',4)==4 and set(p['attributes'])=={'POSITION'}
        items.append((node['name'],node['extras'],d['materials'][p['material']],
                      get(p['attributes']['POSITION']),get(p['indices'])))
    return items

def write_glb(items):
    d=dict(asset=dict(version='2.0',generator='Twin80 / Astra FullFrame'),
           scene=0,scenes=[dict(nodes=list(range(len(items))))],
           nodes=[],materials=[],meshes=[],accessors=[],bufferViews=[])
    blob=bytearray()
    def acc(a,xyz):
        k=len(d['accessors'])
        d['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=a.nbytes,
                                     target=34962 if xyz else 34963))
        info=dict(bufferView=k,componentType=5126 if xyz else 5125,
                  count=len(a) if xyz else a.size,type='VEC3' if xyz else 'SCALAR')
        if xyz: info.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        d['accessors'].append(info)
        blob.extend(a.tobytes())
        return k
    for i,(name,extras,mat,v,f) in enumerate(items):
        d['nodes'].append(dict(name=name,mesh=i,extras=extras))
        d['materials'].append(mat)
        p=dict(attributes=dict(POSITION=acc(v,True)),indices=acc(f,False),material=i)
        d['meshes'].append(dict(name=name,primitives=[p]))
    d['buffers']=[dict(byteLength=len(blob))]
    raw=json.dumps(d,ensure_ascii=False,separators=(',',':')).encode()
    raw+=b' '*(-len(raw)%4)
    return (struct.pack('<4sIIII',b'glTF',2,len(raw)+len(blob)+28,len(raw),0x4e4f534a)
            +raw+struct.pack('<II',len(blob),0x004e4942)+blob)

def cad(item):
    # Preserve source topology. Snap source positions to their original 0.0001 mm precision.
    return M(Mesh(np.round(item[3]*1000,4),item[4]))

def cyl(x,y,r,z0,z1):
    return M.cylinder(z1-z0,r,r,96).translate((x,y,z0))

def quad(x,y,X,Y):
    return CS.square((X-x,Y-y)).translate((x,y))

def save_stl(plate, STL):
    q=plate.to_mesh()
    v=q.vert_properties[:,:3].copy()
    f=q.tri_verts.copy()
    tri=v[f]
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    area2=np.linalg.norm(normal,axis=1)
    assert np.min(area2)>0
    records=np.zeros(len(f),dtype=[('v','<f4',(12,)),('attr','<u2')])
    records['v']=np.column_stack((normal/area2[:,None],tri.reshape(-1,9)))
    STL.write_bytes(b'Twin80 FullFrame / assembly mm'.ljust(80)+
                    struct.pack('<I',len(f))+records.tobytes())
    return v,f

def stl_check(STL):
    raw=STL.read_bytes()
    n=struct.unpack_from('<I',raw,80)[0]
    assert len(raw)==84+50*n
    rec=np.frombuffer(raw,offset=84,dtype=[('normal','<f4',3),('tri','<f4',(3,3)),('attr','<u2')])
    tri=rec['tri'].astype(float)
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    area2=np.linalg.norm(normals,axis=1)
    assert area2.min()>0 and np.min(np.sum(normals/area2[:,None]*rec['normal'],axis=1))>.99999
    v,rev=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    f=rev.reshape(-1,3).astype('uint32')
    edges=np.column_stack((f.ravel(),np.roll(f,-1,axis=1).ravel()))
    assert np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)[1].tolist()==[2]*(n*3//2)
    assert set(map(tuple,edges))==set(map(tuple,edges[:,::-1]))
    signed=np.sum(np.einsum('ij,ij->i',tri[:,0],normals))/6
    m=M(Mesh(v.astype('float32'),f))
    assert len(m.decompose())==1 and signed>0 and abs(signed-m.volume())<.001
    return m,len(v),n,signed

def project(item):
    # No angular culling. Use all triangles with nonzero XY determinant, at every depth.
    xy=item[3].astype(float)[item[4],:2]*1000
    a,b=(xy[:,1]-xy[:,0]),(xy[:,2]-xy[:,0])
    valid=a[:,0]*b[:,1]!=a[:,1]*b[:,0]
    return sh.union_all(sh.polygons(xy[valid]))

def bounds(items):
    v=np.vstack([t[3] for t in items]).astype(float)*1000
    return np.round([*v.min(0),*v.max(0)],4)

