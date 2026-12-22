"""Continue the existing side taper to Z=-47 on both halves. Units mm."""
import numpy as np
from manifold3d import Mesh,Manifold

def apply(body):
    mesh=body.to_mesh()
    v=mesh.vert_properties[:,:3].copy()
    f=mesh.tri_verts.copy()
    x,y,z=v.T
    # Preserve the earlier shoulder, inner web and the rear plate datum exactly.
    for side in (-1,1):
        seam=(abs(z+47)<.00015)&(abs(y)<=27.0001)
        outer=seam&(abs(x*side-104.8)<.00015)
        ref=seam&(abs(x*side-104.2895)<.00015)&(abs(abs(y)-27)<.0001)
        assert ref.sum()==1 and outer.sum()==2
        tip,=np.flatnonzero(outer&(abs(abs(y)-27)<.0001))
        end,=np.flatnonzero(outer&(abs(y)<.0001))
        keep,=np.flatnonzero(ref)
        v[end,0]=v[keep,0]
        f[f==tip]=keep
    f=f[(f!=np.roll(f,1,axis=1)).all(axis=1)]
    used,inv=np.unique(f.ravel(),return_inverse=True)
    result=Manifold(Mesh(v[used],inv.reshape(-1,3).astype('uint32')))
    assert result.status()==body.status() and len(result.decompose())==1
    assert abs((Manifold(mesh).volume()-result.volume())-27*.5105*1.1412)<.005
    return result
