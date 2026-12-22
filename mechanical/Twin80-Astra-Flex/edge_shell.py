"""Twin80 Flex shells in assembly mm. After cob.revise in build.py use

    import edge_shell
    for i in (61, 62):
        items[i] = edge_shell.apply(items[i])

Flex baseline check (61 / 62), with no other geometry edits:
- Four local cuts per shell, 13.3052 / 11.9588 mm³ removed. No added
  volume, unchanged bounds and genus, one closed solid per STL and GLB.
- Cut limits Z -46.628 to 110.915 / -46.546 to 94.491. Cut vertices
  within 0.456 mm of their original ridge in XY at the same Z.
- STL circle fits at Z -44, -40, -36, -30, 0, 44.5, 84, 90 in the plane
  normal to each ridge: 64 radii in 0.99994..1.00002 mm (16 chords).
- Top cover outer seam gap 0.300 mm. Flat at the drawer opening 0.286 mm.
  Check subtraction on STL or native solids. Flex cad() rounds GLB to
  0.0001 mm and retriangulated slopes can show thin residuals on readback.
"""
import numpy as np
from manifold3d import Manifold, Mesh64, OpType


# Each pair gives a longitudinal ridge at Z=-32 and at the rear step Z=-47.
# Work in +X, +|Y|. For the second ridge exchange X and |Y| so the first
# coordinate always points out of the flat side adjacent to the chamfer.
_UPPER = (((111., 56.), (104.2895, 57.5789)), ((63.4, 103.6), (63.4, 98.4684)))
_LOWER = (((111., 47.), (104.2895, 43.8421)), ((55., 103.), (51.8421, 96.2895)))


def _profile(slope):
    """R1 in the plane normal to the ridge, projected along it to constant Z."""
    axis = np.r_[slope, 1.]
    a = np.array([1., 0., -slope[0]])
    b = np.array([1., 1., -sum(slope)])
    a /= np.linalg.norm(a)
    b /= np.linalg.norm(b)
    center = -(a + b) / (1 + a @ b)
    t = np.linspace(0., np.arccos(a @ b), 17)[:, None]
    normal = np.cross(axis / np.linalg.norm(axis), a)
    arc = center + np.cos(t) * a + np.sin(t) * normal
    xy = arc[:, :2] - arc[:, 2:] * slope
    # Extend the two end chords past tangency to avoid grazing the input mesh.
    xy[[0, -1]] += 2 * (xy[[0, -1]] - xy[[1, -2]])
    return np.vstack((xy, [.7, 0.]))


def _tool(start, rear):
    start = np.array(start)
    slope = (start - rear) / 15.
    straight, taper = _profile(np.zeros(2)), _profile(slope)
    # Blend across 1 mm at the change in slope. Withdraw before the rear
    # flange. The front bevel itself clips the tool, preserving the nose.
    rings = []
    n = len(straight)
    for z, profile in [(-47., taper + [.12, 0.]), (-45., taper),
                       (-33., taper), (-32., straight), (115., straight)]:
        p = start + min(0., z + 32.) * slope
        rings.append(np.column_stack((profile + p, np.full(n, z))))
    faces = []
    last = (len(rings) - 1) * n
    for j in range(n - 2):
        faces.extend([(n - 1, j, j + 1), (last + n - 1, last + j + 1, last + j)])
    for k in range(0, last, n):
        for j in range(n):
            a, b = k + j, k + (j + 1) % n
            faces.extend([(a, a + n, b + n), (a, b + n, b)])
    # Match Flex's float32 mesh tolerance so nearly coplanar triangles on
    # the lower nose do not leave tiny slivers in the exported STL.
    tool = Manifold(Mesh64(np.vstack(rings), np.array(faces, dtype=np.uint64)))
    return tool.with_precision(0.)


def apply(m: Manifold) -> Manifold:
    """Subtract the four local R1 tools on one unscaled shell, leaving Y=0 intact."""
    bounds = m.bounding_box()
    upper = bounds[1] >= -1e-4
    expected = (-111., 0., -53., 111., 67., 121.1512) if upper else (
        -111., -62.6, -53., 111., 0., 108.)
    if not np.allclose(bounds, expected, atol=.001, rtol=0):
        raise ValueError("Expected Twin80 Flex shell 61 or 62 in assembly mm")
    side, rim = (_tool(*pair) for pair in (_UPPER if upper else _LOWER))
    rim = rim.mirror((1., -1., 0.))
    tools = []
    for cutter in (side, rim):
        if not upper:
            cutter = cutter.mirror((0., 1., 0.))
        tools.extend([cutter, cutter.mirror((1., 0., 0.))])
    return Manifold.batch_boolean([m, *tools], OpType.Subtract)
