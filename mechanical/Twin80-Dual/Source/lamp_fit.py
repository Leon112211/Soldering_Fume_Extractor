"""Expose the unmodified inlet flare. Dimensions in mm, Y up, Z front."""
from build import box, M, CS, slab, np, read_glb, I, cad
import cob

def strip():
    # The source part is a 100 x 3 x 1 mm rectangular envelope including tape.
    # Shift by 0.08 microns to avoid float32 triangle penetration on the shared plane.
    return M.hull_points([(x,*cob.local(t,h+0.00008)) for x in (-50,50)
                          for t in (-1.5,1.5) for h in (0,1)])

def opening():
    # Single rounded tangential feedthrough, no open trough or mounting ledge.
    angle=30
    p=np.array([55.30,41.5,109.95])
    return slab(CS.square((2.40,1.20),True).offset(1.1,quality=48),-6,6).rotate((-90-angle,0,0)).translate(p)

def restore(m):
    # Use the common unbroken shell before the Flex cable bed was added.
    patch=box(50,61,38,48,90,115)
    ref=cad(read_glb(I/'CleanFront.glb')[0])
    plain=((m-patch)+(ref^patch)).as_original().simplify(.00001)
    result=(plain-opening()).as_original().simplify(.00001)
    assert len(result.decompose())==1 and result.volume()>0
    return result
