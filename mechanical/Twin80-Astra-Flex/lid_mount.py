"""Four paired Ø5 × 2 magnets for Twin80 Flex, assembly coordinates in mm.

Call after edge_shell and edge_cover. Pass either design 99 or the fused
A-Trial print. Keep design 100 and the original four stops and guides.
"""
from manifold3d import Manifold, OpType


POINTS = [(x, z) for z in (7., 87.) for x in (-90.5, 90.5)]
SHELL_FACE = 61.25
LID_FACE = 61.55
RECESS = .10
THICKNESS = 2.
DEPTH = RECESS + THICKNESS


def _bank(body, face, direction, root):
    # Local +Z runs into the plastic from each exposed socket face.
    def disk(a, b, radius, end_radius=None):
        end = radius if end_radius is None else end_radius
        return Manifold.cylinder(b - a, radius, end, 96).translate((0., 0., a))

    def copies(tool):
        oriented = tool.rotate((-90 * direction, 0., 0.))
        return Manifold.batch_boolean(
            [oriented.translate((x, face, z)) for x, z in POINTS], OpType.Add)

    # Flare the last 0.6 mm at the root and overlap the host by 0.2.
    length = (root - face) * direction
    pad = disk(0., length - .6, 4.2) + disk(length - .6, length + .2, 4.2, 5.)
    from magnetic import pocket as socket
    pocket = socket(DEPTH)
    magnets = copies(disk(RECESS, RECESS + THICKNESS, 2.5))
    return (body + copies(pad)) - copies(pocket), magnets


def apply(upper: Manifold, cover: Manifold):
    """Return upper, cover, four shell magnets, four lid magnets, in mm."""
    upper, fixed = _bank(upper, SHELL_FACE, -1, 55.8)
    cover, moving = _bank(cover, LID_FACE, 1, 64.)
    return upper, cover, fixed, moving


# Assembly Y is the print vertical. Use an identical welded mesh to the
# approved trial, including the original radii at the four guide tips.
LAND_Y = 59.20

def level_lid(cover):
    import numpy as np
    from manifold3d import Mesh
    mesh = cover.to_mesh()
    tri = mesh.vert_properties[:, :3][mesh.tri_verts]
    pts, index = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    welded = Manifold(Mesh(pts, index.reshape(-1, 3).astype('uint32'))).to_mesh()
    v = welded.vert_properties[:, :3].copy()
    tips = (abs(v[:, 0]) > 96) & (abs(v[:, 1]-60.2) < .0001)
    for x in (-97.2, 97.2):
        for z in (7, 87):
            assert (tips & (abs(v[:, 0]-x)<1.11) & (abs(v[:, 2]-z)<4.51)).sum() >= 4
    v[tips, 1] = LAND_Y
    # Trim the underside only, without touching the retaining faces.
    tool = Manifold.cube((85, LAND_Y-52, 11)).translate((-54, 52, 87))
    flat = Manifold(Mesh(v, welded.tri_verts.copy())) - tool
    assert len(flat.decompose()) == 1 and abs(flat.bounding_box()[1]-LAND_Y)<1e-5
    return flat


def print_pose(cover):
    return cover.rotate((90, 0, 0)).translate((0, 0, -LAND_Y))
