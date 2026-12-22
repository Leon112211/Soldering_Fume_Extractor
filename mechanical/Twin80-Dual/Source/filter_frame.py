"""Supplier-required 8 mm face border on both filter variants, units mm."""
from build import CS, slab, quad, np

BORDER = 8.
def cartridge(frame, paper, depth):
    # Preserve the stock R5 outer contour, axial centre and pleat pattern.
    rim = max(frame.slice(44.5).simplify(.0001).to_polygons(),key=lambda p:np.ptp(p[:,0]))
    left, bottom, right, top = -100+BORDER, -42.25+BORDER, 100-BORDER, 47.75-BORDER
    opening = quad(left,bottom,right,top)
    shell = slab(CS([rim])-opening,44.5-depth/2,44.5+depth/2)
    origin = (0.,2.75,44.5)
    ext = np.array(paper.bounding_box()).reshape(2,3)
    assert np.allclose(np.ptp(ext,axis=0)[:2],[188,78])
    fold = paper.translate(tuple(-np.array(origin))).scale(((right-left)/188,(top-bottom)/78,depth/20)).translate(origin)
    assert len(shell.decompose())==1 and shell.volume()>0 and fold.volume()>0
    assert abs((fold^shell).volume())<.001
    return shell,fold
