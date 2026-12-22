"""Twin80-Dual design 0. Re-loft only the two inner flanks, in assembly mm."""
import numpy as np
import shapely as sh
from manifold3d import Manifold, Mesh


def _profiles(tri, ys, zs):
    """Evaluate the source polyhedral graph x(y,z) by slicing its edges."""
    a = tri.reshape(-1, 3)
    b = np.roll(tri, -1, axis=1).reshape(-1, 3)
    rows = []
    for y in ys:
        take = (a[:, 1] <= y) != (b[:, 1] <= y)
        u, d = a[take], b[take]-a[take]
        p = u + d * ((y-u[:, 1])/d[:, 1])[:, None]
        p = p[p[:, 2].argsort()]
        rows.append(np.interp(zs, p[:, 2], abs(p[:, 0])))
    return np.array(rows)


def _blend(t):
    u = np.clip(t, 0, 1)
    return u*u*(3-2*u)


def _loft(tri, side):
    # Sample into the fixed straight tail at each end before convolving.
    ys = np.r_[-31.25, np.arange(-30., 30.01, 1.5), 30.75]
    zs = np.arange(60., 123., .1)
    src = _profiles(tri, ys, zs)
    t = np.arange(-60, 61)*.1
    kernel = np.exp(-.5*(t/1.65)**2)
    sm = np.array([np.convolve(row, kernel/kernel.sum(), 'same') for row in src])
    end = 107+.29*ys[:, None]
    z = np.arange(66., 91.1, .4)[None, :]+ys[:, None]*0
    z = np.hstack([z, 91.2+(end-.45-91.2)*np.linspace(0, 1, 41)])
    y = np.broadcast_to(ys[:, None], z.shape)
    def sample(data):
        return np.array([np.interp(zi, zs, row) for zi, row in zip(z, data)])
    base = sample(src)
    # End with zero slope at the tilted inlet land. Match the filtered
    # position and derivative 5 mm upstream of that land.
    length = 5.
    edge = np.array([np.interp(e-length+np.array([-.1,0,.1]), zs, row)
                     for e, row in zip(end[:,0],sm)])
    d = (edge[:,2:] - edge[:,:1])/.2
    s = np.clip((end-z)/length,0,1)
    tip = 100 + (edge[:,1:2]-100)*_blend(s) + length*d*s*s*(1-s)
    target = np.where(end-z < length,tip,sample(sm))
    w = _blend((36-abs(y))/9)*_blend((z-66)/4)
    x = base + w*(target-base)
    return np.stack([side*x, y, z], axis=2)


def _patch(v, faces, side, offset):
    x,y,z = v.T
    region = (side*x>78) & (abs(y)<35.8) & (z<=107.001+.29*y)
    tri = v[faces]
    normal = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    take = region[faces].all(1) & (normal[:, 0]*side<0) & (tri[:, :, 2].max(1)>=71)
    old = faces[take]
    edges = set(zip(old.ravel(),np.roll(old,-1,axis=1).ravel()))
    link = {i:j for i,j in edges if (j,i) not in edges}
    ring = [min(link)]
    while link:
        ring.append(link.pop(ring[-1]))
    assert ring[-1]==ring[0]
    ring.pop()
    grid = _loft(v[old],side)
    idx = np.arange(grid.shape[0]*grid.shape[1]).reshape(grid.shape[:2])+offset
    rim = np.r_[idx[0,:],idx[1:,-1],idx[-1,-2::-1],idx[-2:0:-1,0]]
    # Stitch the regular loft to the unmodified, irregular source perimeter.
    pts = grid.reshape(-1,3)
    a,b = v[ring,1:], pts[rim-offset,1:]
    band = sh.Polygon(a,[b])
    assert band.is_valid
    lookup = {tuple(p):i for p,i in zip(np.vstack([a,b]),np.r_[ring,rim])}
    strips = sh.get_coordinates(sh.constrained_delaunay_triangles(band)).reshape(-1,4,2)
    joins = np.array([[lookup[tuple(q)] for q in t[:3]] for t in strips])
    det = np.linalg.det(strips[:,1:3]-strips[:,0:1])
    joins[det*side>0] = joins[det*side>0,::-1]
    i,j,k,l = (a.ravel() for a in (idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]))
    panels = np.vstack([np.c_[i,j,k],np.c_[i,k,l]])
    return take, pts, np.vstack([joins,panels[:,::-side]])


def _stl_topology(v, f):
    # T20 cad() snaps two coincident vertices and two collinear triangles.
    # Weld only exact duplicates, then split the opposite edge in place.
    tri = v[f]
    null = ~np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]).any(1)
    if not null.any():
        return f
    zero, keep = f[null], f[~null].copy()
    for face in zero:
        if np.min(abs(v[face,0]))<=78:
            raise ValueError("Unexpected degenerate face outside sidewall")
        a,b,c = v[face]
        lengths = np.linalg.norm([a-b,b-c,c-a], axis=1)
        if lengths.min()==0:
            i,j,k = np.roll(face,-int(lengths.argmin()))
            keep[keep==j] = i
            continue
        i,j,k = np.roll(face,-int(lengths.argmax()))
        opposite, = np.flatnonzero((keep==i).any(1)&(keep==j).any(1))
        row = keep[opposite]
        h, = row[(row!=i)&(row!=j)]
        keep[opposite] = [j,k,h]
        keep = np.vstack([keep,[k,i,h]])
    return keep


def apply(m):
    q = m.to_mesh()
    v, f = q.vert_properties[:,:3].astype(float), q.tri_verts
    right, vr, fr = _patch(v,f,1,len(v))
    left, vl, fl = _patch(v,f,-1,len(v)+len(vr))
    vertices = np.vstack([v,vr,vl])
    mesh = np.vstack([f[~(left|right)],fr,fl])
    mesh = _stl_topology(vertices,mesh)
    used, index = np.unique(mesh.ravel(),return_inverse=True)
    result = Manifold(Mesh(vertices[used].astype('float32'),index.reshape(-1,3).astype('uint32')))
    assert result.status()==m.status() and not result.is_empty()
    return result
